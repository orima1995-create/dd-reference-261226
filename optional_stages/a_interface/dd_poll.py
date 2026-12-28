#!/usr/bin/env python3
"""Programmatic DD poller: fetch by program, wake AI only on diff/failure.

Run by the dd-reflect-poll hook every 60s. No AI runs on a QUIET poll.
This program never writes to display host, never marks deployed, never edits
state/view/ledger itself: it runs dd_diff_fetch.py once (which owns
fetch state) and decides silent vs wake from its JSON output plus the
reflect ledger's last line.

Decision JSON on stdout: {"decision": "silent"|"wake", "reason": ...,
"disable": bool, "payload": {...}}. Exit 0 always (decision is data).

When the DD decision is silent (and not dry-run), a_notify_channel.pull_decide()
checks the PC for newly queued A-request notifications. Route is
SD -> parent AI -> subagent: only requests whose parent is this VM
(self, plus peer parent channel) wake the AI; seat-* requests stay queued
for the 親AI parent to pull and are never substitute-delivered by the local AI.
"""
import json, os, subprocess, sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))
DEADLINE = (datetime.fromisoformat(os.environ["SD_POLL_DEADLINE"]) if os.environ.get("SD_POLL_DEADLINE") else datetime(2999, 1, 1, tzinfo=JST))
STOP_CLASS = {"STATE_BROKEN", "VIEW_BROKEN", "TAMPERED",
              "VALIDATION_FAILED", "PERMISSION"}
POLL_STATE = HERE / "dd_poll_state.json"


def parse_ts(s):
    try:
        return datetime.fromisoformat(s)
    except Exception:
        return None


def load_ledger_last(path):
    """Return (last_dict_or_None, error_or_None). Validates every line."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError as e:
        return None, f"ledger unreadable: {type(e).__name__}"
    last = None
    for ln in lines:
        if not ln.strip():
            continue
        try:
            last = json.loads(ln)
        except Exception:
            return None, "ledger line not JSON"
        if not isinstance(last, dict):
            return None, "ledger line not object"
    if last is None:
        return None, "ledger empty"
    return last, None


def decide(result, ledger, ledger_err, now, prev, lock_age_sec=None):
    """Pure decision. prev: poll state dict {wake_key, wake_at}."""
    payload = {}
    if result:
        for k in ("outcome", "classification", "cursor_after",
                  "deployed_up_to_comment_id", "envelope_added",
                  "scanned_new", "view_sha256_after", "backoff_until",
                  "comments_total"):
            payload[k] = result.get(k)

    def wake(reason, key, window_sec, disable=False):
        # Dedupe: same key woken within window -> silent (AI on it).
        if prev.get("wake_key") == key:
            at = parse_ts(prev.get("wake_at") or "")
            if at and (now - at).total_seconds() < window_sec:
                return {"decision": "silent", "reason": f"dedupe:{reason}",
                        "disable": False, "payload": payload, "wake_key": key}
        return {"decision": "wake", "reason": reason, "disable": disable,
                "payload": payload, "wake_key": key}

    if now >= DEADLINE:
        return wake("deadline", "deadline", 10**9, disable=True)
    if ledger_err:
        payload["ledger_error"] = ledger_err
        return wake("ledger_broken", f"ledger:{ledger_err}", 86400)
    if lock_age_sec is not None and lock_age_sec > 35 * 60:
        payload["lock_age_sec"] = int(lock_age_sec)
        return wake("reflect_lock_stale", "lock_stale", 3600)
    if ledger.get("event") == "reflect_intent":
        at = parse_ts(ledger.get("at") or "")
        age = (now - at).total_seconds() if at else 10**9
        if age > 15 * 60:  # younger: a reflect is probably in flight
            payload["intent_id"] = ledger.get("intent_id")
            return wake("intent_reconcile",
                        f"intent:{ledger.get('intent_id')}", 3600)
        return {"decision": "silent", "reason": "intent_in_flight",
                "disable": False, "payload": payload, "wake_key": prev.get("wake_key")}

    outcome = (result or {}).get("outcome")
    if outcome == "skipped_backoff":
        return {"decision": "silent", "reason": "backoff",
                "disable": False, "payload": payload, "wake_key": prev.get("wake_key")}
    if outcome != "success":
        cls = (result or {}).get("classification") or "UNKNOWN"
        key = f"fail:{cls}:{(result or {}).get('backoff_until')}"
        return wake(f"fetch_failure:{cls}", key, 86400,
                    disable=cls in STOP_CLASS)

    cursor = result.get("cursor_after")
    deployed = result.get("deployed_up_to_comment_id")
    sha = result.get("view_sha256_after")
    diff = (sha != ledger.get("last_reflected_sha256")) or (
        isinstance(cursor, int) and isinstance(deployed, int)
        and deployed < cursor)
    if not diff:
        return {"decision": "silent", "reason": "quiet",
                "disable": False, "payload": payload, "wake_key": None}

    # Diff exists: AI wakes. Reason distinguishes reflectable vs blocked.
    if not ledger.get("reflect_enabled", True):
        return wake("diff_reflect_disabled", f"disabled:{sha}", 86400)
    if ledger.get("pending_screen_check"):
        return wake("diff_pending_screen_check", f"pending:{sha}", 86400)
    if (ledger.get("consecutive_auto_reflects") or 0) >= 10:
        return wake("diff_consecutive_limit", f"limit:{sha}", 86400)
    checked = parse_ts(ledger.get("screen_checked_at") or "")
    if checked is None or (now - checked) > timedelta(hours=24):
        return wake("diff_screen_check_due", f"screen:{sha}", 86400)
    return wake("diff_reflect", f"diff:{sha}:{cursor}", 20 * 60)


def maybe_a_notify(d, pull_fn=None):
    """A指示欄の新規queued通知を、既存判定が silent の時だけ確認する。

    既存の差分反映・失敗 wake を優先し、wake 済みなら呼ばない。
    import/実行失敗時は silent を維持し payload に注記する。
    新規 queued のうち親がself側のものだけ wake reason=a_request_notify。
    seat-* は親AI (親AI) の pull 用に queued のまま残し、代替配送しない。
    """
    if d.get("decision") != "silent":
        return d
    try:
        if pull_fn is None:
            import a_notify_channel
            pull_fn = a_notify_channel.pull_decide
        res = pull_fn()
    except Exception as e:
        d["payload"]["a_notify_error"] = type(e).__name__
        return d
    if res.get("decision") == "wake" and res.get("requests"):
        payload = dict(d["payload"])
        payload["requests"] = res["requests"]
        payload["channel_map"] = res.get("channel_map") or {}
        payload["a_notify_claim"] = res.get("claim")
        key = "a_request:" + ",".join(sorted(
            f"{r.get('request_id')}:{r.get('body_sha256')}"
            for r in res["requests"]))
        return {"decision": "wake", "reason": "a_request_notify",
                "disable": False, "payload": payload, "wake_key": key}
    d["payload"]["a_notify"] = res.get("reason")
    if res.get("held_for_parent"):
        d["payload"]["held_for_parent"] = res["held_for_parent"]
    return d


def main():
    now = datetime.now(JST)
    dry = os.environ.get("HATCH_HOOK_DRY_RUN") == "1"
    ledger, ledger_err = load_ledger_last(HERE / "dd_reflect_ledger.jsonl")
    prev = {}
    try:
        prev = json.loads(POLL_STATE.read_text(encoding="utf-8"))
    except Exception:
        prev = {}
    lock = HERE / "dd_reflect.lock"
    lock_age = None
    if lock.exists():
        lock_age = now.timestamp() - lock.stat().st_mtime

    if dry:
        # No fetch, no state writes: decide on files as they stand.
        result = {"outcome": "success", "cursor_after": None,
                  "deployed_up_to_comment_id": None,
                  "view_sha256_after": (ledger or {}).get("last_reflected_sha256")}
        d = decide(result, ledger or {}, ledger_err, now, prev, lock_age)
        d["dry_run"] = True
        ppeert(json.dumps(d, ensure_ascii=False))
        return 0

    if now >= DEADLINE:
        result = None
    else:
        r = subprocess.run([sys.executable, str(HERE / "dd_diff_fetch.py")],
                           capture_output=True, text=True, timeout=300,
                           cwd=HERE)
        try:
            result = json.loads(r.stdout.strip().splitlines()[-1])
        except Exception:
            result = {"outcome": "failure", "classification": "UNKNOWN",
                      "backoff_until": None}
    d = decide(result, ledger or {}, ledger_err, now, prev, lock_age)
    if d["decision"] == "wake" and d["reason"] == "diff_reflect":
        # Program-only PC reflect first: POST to the PC receiver, verify
        # SHA, mark, ledger -- no AI. AI wakes only if the program is
        # blocked (receiver not live / unreachable) or result unknown.
        try:
            import dd_push
            push = dd_push.attempt(ledger or {}, result or {}, now=now)
        except Exception as e:
            push = {"status": "unknown",
                    "reason": "push_error:" + type(e).__name__}
        d["payload"]["push_status"] = push.get("status")
        d["payload"]["push_reason"] = push.get("reason")
        if push.get("status") == "pushed":
            d = {"decision": "silent", "reason": "program_pushed",
                 "disable": False, "payload": d["payload"],
                 "wake_key": None}
        elif push.get("status") == "unknown":
            d["reason"] = "push_result_unknown"
    # A指示欄の通知確認は silent の時だけ (dry_run は上の早期returnで除外済み)。
    # program_pushed で silent になった場合も同pollで確認し、60秒遅らせない。
    d = maybe_a_notify(d)
    if d["decision"] == "wake":
        POLL_STATE.write_text(json.dumps(
            {"wake_key": d["wake_key"], "wake_at": now.isoformat(),
             "reason": d["reason"]}, ensure_ascii=False), encoding="utf-8")
    elif d["wake_key"] is None and prev:
        POLL_STATE.write_text("{}", encoding="utf-8")
    ppeert(json.dumps(d, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
