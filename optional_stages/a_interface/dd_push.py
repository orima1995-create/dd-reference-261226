#!/usr/bin/env python3
"""Program-only PC reflect: POST the view to the PC receiver. No AI.

Called by dd_poll.py when a reflectable diff exists. On success the PC
file is written by the receiver program, verified by SHA, marked
deployed, and recorded in the ledger -- all by program, silent.
AI wakes only when this returns blocked/unknown (障害・承認が要る時).

Returns dict: {"status": "pushed"|"blocked"|"unknown", "reason": ...}
"""
import hashlib, json, os, subprocess, sys, urllib.request, urllib.error
import uuid
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))
URL = os.environ.get("SD_PUSH_URL", "http://127.0.0.1:9444/api/dd-signal-view-push")
ORIGIN = os.environ.get("SD_PUSH_ORIGIN", "http://127.0.0.1:9444")
PUSH_STATE = HERE / "dd_push_state.json"
RETRY_SUPPRESS_SEC = 20 * 60


def _now():
    return datetime.now(JST)


def _append_ledger(entry):
    path = HERE / "dd_reflect_ledger.jsonl"
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    for l in lines:
        json.loads(l)  # validate all before appending
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    last = [l for l in path.read_text(encoding="utf-8").splitlines() if l.strip()][-1]
    assert json.loads(last)["intent_id"] == entry["intent_id"]


def _entry(ledger, event, run_id, target_sha, cursor, deployed_before, **kw):
    e = dict(ledger)
    e.update({
        "at": _now().isoformat(), "event": event, "intent_id": run_id,
        "run_id": run_id, "target_sha256": target_sha,
        "scanned_up_to_comment_id": cursor,
        "deployed_before": deployed_before,
        "deployed_after": deployed_before,
        "stage_reached": "intent" if event == "reflect_intent" else kw.pop("stage", event),
    })
    e.update(kw)
    return e


def _post(body, token, sha, cursor, timeout=30):
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Content-Type": "application/json",
        "Origin": ORIGIN,
        "X-DD-Push-Token": token,
        "X-DD-View-Sha256": sha,
        "X-DD-Cursor": str(cursor),
    })
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy") or ""
    handlers = []
    if proxy:
        # Port 3130 on the runtime proxy selects the Tailscale tunnel.
        ts_proxy = proxy.rsplit(":", 1)[0] + ":3130"
        handlers.append(urllib.request.ProxyHandler(
            {"https": ts_proxy, "http": ts_proxy}))
    opener = urllib.request.build_opener(*handlers)
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status, json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8"))
        except Exception:
            return e.code, {}
    except Exception as e:
        # Connection refused / DNS / tunnel down: the receiver never saw
        # the request, so no PC write happened. Definitive blocked.
        return None, {"error": type(e).__name__}


def attempt(ledger, result, now=None, post=None):
    """Try one program reflect. Caller (dd_poll) already decided the diff
    is reflectable (enabled, not pending, under limits, screen fresh)."""
    now = now or _now()
    post = post or _post
    cursor = result.get("cursor_after")
    deployed = result.get("deployed_up_to_comment_id")
    target_sha = result.get("view_sha256_after")
    view = HERE / "dd_signal_view.json"
    body = view.read_bytes()
    if hashlib.sha256(body).hexdigest() != target_sha:
        return {"status": "blocked", "reason": "view_sha_changed"}
    # Suppress identical blocked retries (receiver not live yet etc.).
    try:
        st = json.loads(PUSH_STATE.read_text(encoding="utf-8"))
    except Exception:
        st = {}
    if st.get("target_sha") == target_sha and st.get("blocked_reason"):
        at = st.get("at") or ""
        try:
            age = (now - datetime.fromisoformat(at)).total_seconds()
        except Exception:
            age = RETRY_SUPPRESS_SEC + 1
        if age < RETRY_SUPPRESS_SEC:
            return {"status": "blocked", "reason": st["blocked_reason"],
                    "cached": True}
    lock = HERE / "dd_reflect.lock"
    run_id = str(uuid.uuid4())
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return {"status": "blocked", "reason": "lock_exists"}
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"run_id": run_id, "started_at": now.isoformat(),
                       "intent_ref": run_id, "by": "dd_push.py"}, f)
        try:
            token = (HERE / "a_interface_token.txt").read_text(
                encoding="utf-8").strip()
        except OSError:
            return {"status": "blocked", "reason": "token_missing"}
        _append_ledger(_entry(
            ledger, "reflect_intent", run_id, target_sha, cursor, deployed,
            pc_sha256_before=ledger.get("last_reflected_sha256"),
            pc_sha256_after=None, backup_path=None,
            note="プログラム反映intent（dd_push.py、AI不使用）。"))
        status, resp = post(body, token, target_sha, cursor)
        if status is None:
            reason = "receiver_unreachable"
            _append_ledger(_entry(
                ledger, "reflect_failed", run_id, target_sha, cursor,
                deployed, stage="push_blocked",
                pc_sha256_before=ledger.get("last_reflected_sha256"),
                pc_sha256_after=None, backup_path=None,
                last_failure_class=reason,
                note="受信口へ到達できずPC書込なし（プログラム判定）。"))
            PUSH_STATE.write_text(json.dumps(
                {"target_sha": target_sha, "blocked_reason": reason,
                 "at": now.isoformat()}, ensure_ascii=False),
                encoding="utf-8")
            return {"status": "blocked", "reason": reason}
        if status != 200 or not resp.get("ok"):
            reason = ("receiver_not_live" if status in (404, 405, 501, 503)
                      else "receiver_rejected_%s" % status)
            _append_ledger(_entry(
                ledger, "reflect_failed", run_id, target_sha, cursor,
                deployed, stage="push_blocked",
                pc_sha256_before=ledger.get("last_reflected_sha256"),
                pc_sha256_after=None, backup_path=None,
                last_failure_class=reason,
                note="受信口が書込を受け付けずPC書込なし（プログラム判定）。"))
            PUSH_STATE.write_text(json.dumps(
                {"target_sha": target_sha, "blocked_reason": reason,
                 "at": now.isoformat()}, ensure_ascii=False),
                encoding="utf-8")
            return {"status": "blocked", "reason": reason}
        if resp.get("pc_sha256_after") != target_sha:
            # Response claims success but SHA disagrees: result unknown,
            # intent stays open for reconciliation (障害としてAI起床).
            return {"status": "unknown", "reason": "readback_sha_mismatch"}
        # Mark deployed only after verified PC readback SHA.
        if isinstance(cursor, int) and isinstance(deployed, int) \
                and deployed < cursor:
            r = subprocess.run(
                [sys.executable, str(HERE / "dd_diff_fetch.py"),
                 "--mark-deployed", str(cursor)],
                capture_output=True, text=True, timeout=120, cwd=HERE)
            if r.returncode != 0:
                return {"status": "unknown", "reason": "mark_failed"}
        consecutive = (ledger.get("consecutive_auto_reflects") or 0) + 1
        total = (ledger.get("auto_reflect_total") or 0) + 1
        pending = consecutive >= 10
        counters = {k: 0 for k in (ledger.get("counters") or {})}
        _append_ledger(_entry(
            ledger, "reflect_done", run_id, target_sha, cursor, deployed,
            stage="mark_done", deployed_after=cursor,
            last_reflected_sha256=target_sha,
            pc_sha256_before=resp.get("pc_sha256_before"),
            pc_sha256_after=target_sha,
            backup_path=resp.get("backup_path"),
            consecutive_auto_reflects=consecutive,
            auto_reflect_total=total, counters=counters,
            last_failure_class=None,
            pending_screen_check=pending,
            pending_screen_check_since=now.isoformat() if pending else None,
            screen_check_due_reason="consecutive_limit" if pending else None,
            note="プログラム反映成功（dd_push.py、AI不使用）。"
                 "読み戻しSHA目標一致後にmark。"
                 "反映は到達・既読・承認・本人確認・通知・B接続を意味しない。"))
        PUSH_STATE.write_text("{}", encoding="utf-8")
        return {"status": "pushed", "reason": "program_pushed",
                "backup_path": resp.get("backup_path")}
    finally:
        try:
            cur = json.loads(lock.read_text(encoding="utf-8"))
            if cur.get("run_id") == run_id:
                lock.unlink()
        except Exception:
            pass
