#!/usr/bin/env python3
"""A指示欄の通知を実チャネルへ流す local host 側プログラム配線。AI不使用。

経路は 新SD(A窓) -> 親AI -> サブエージェント で固定する。親AIは
新SDに繋がったAIであり、宛先seatへの配布はその親AIが行う。
このlocal host (self/the local AI) が親でない宛先 (seat-*) は代替配送しない:
selfを起こさず、seen も付けず、queued のまま親AI (親AI) の pull に残す。
selfが親/宛先本人であるもの (self) と、親本人宛ての既存チャネル
(peer = existing-thread返信) だけがselfを起こす。

主張上限:
- queued は adapter 受理まで。本人到達・既読ではない。
- report-delivered は adapter (メール送信) の受理記録まで。本人受領ではない。
- ack/reply は recipient_id の自己申告記録。identity_verified は付けない。

dedupe: a_notify_state.json に request_id+body_sha256 で既知管理する。
pull で新規を wake したら seen として記録し、同じ依頼で連発 wake しない。
report-delivered 成功後は delivered として除外し続ける。
report-failed 成功後は既知を消し、次回 pull で再 wake (再通知) できる。
PC 到達不可は silent (reason=pull_unreachable) とし、状態ファイルに
最終到達時刻 (last_reachable_at) と最終試行時刻を記録する。

CLI:
  python3 a_notify_channel.py pull
      -> JSON 1行 {"decision":"silent"|"wake","reason":...,"requests":[...],
                    "channel_map":{...}}
  python3 a_notify_channel.py report-delivered <request_id> <evidence_ref>
  python3 a_notify_channel.py report-failed    <request_id> <reason>
  python3 a_notify_channel.py report-ack       <request_id> <recipient_id> <evidence_ref>  (本文はstdin、任意)
  python3 a_notify_channel.py report-reply     <request_id> <recipient_id> <evidence_ref>  (本文はstdin、必須)
"""
import copy, json, os, sys, urllib.error, urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
JST = timezone(timedelta(hours=9))
BASE = os.environ.get("A_INTERFACE_BASE", "http://127.0.0.1:9444")
ORIGIN = BASE
PULL_PATH = "/api/a-requests/pull"
REPORT_PATH = "/api/a-requests/report"
TOKEN_FILE = HERE / "a_interface_token.txt"
STATE_PATH = HERE / "a_notify_state.json"
ADAPTER = "a_notify_channel"
CLAIM = "queued_adapter_only_not_person_delivery_not_read_receipt"

# 経路: 新SD -> 親AI -> サブ。親AIは新SDに繋がったAIに依存する。
# このlocal hostの親はself。seat-* の親は 親AI であり、selfは代替配送しない。
LOCAL_PARENT = "self"
# selfが起こされてよい宛先: self自身と、親本人宛ての既存チャネル (peer)。
WAKE_RECIPIENTS = {"self", "peer"}

def parent_for(recipient_id):
    if recipient_id == "parent-coordinator" or (
            isinstance(recipient_id, str)
            and recipient_id.startswith("seat-")):
        return "parent"
    if recipient_id in ("peer", "self"):
        return recipient_id
    return None

# 宛先 -> 経路。seat-* は親AI (親AI) が pull してサブへ配る。
CHANNEL_MAP = {
    "parent-coordinator": {
        "kind": "parent_pull", "parent": "parent",
        "instruction": "新SDに繋がった親AI (親統括) がpullし、親が配布する。self/the local AIは代替配送しない"},
    "seat-*": {
        "kind": "parent_pull", "parent": "parent",
        "instruction": "新SDに繋がった親AI (親統括) がpullし、親が宛先サブへ配る。self/the local AIは代替配送しない"},
    "peer": {
        "kind": "existing_thread_reply", "thread": "existing-thread",
        "instruction": "既存existing-threadスレッドへの返信のみ。新規送信・添付はしない"},
    "self": {
        "kind": "self",
        "instruction": "self自身への連絡のみ。外部送信しない"},
}


def channel_for(recipient_id):
    if recipient_id == "parent-coordinator":
        return dict(CHANNEL_MAP["parent-coordinator"])
    if isinstance(recipient_id, str) and recipient_id.startswith("seat-"):
        return dict(CHANNEL_MAP["seat-*"])
    if recipient_id in ("peer", "self"):
        return dict(CHANNEL_MAP[recipient_id])
    return {"kind": "unknown_hold",
            "instruction": "宛先不明。送信せず親/ownerへ確認する"}


def _now():
    return datetime.now(JST)


def _key(request_id, body_sha256):
    return f"{request_id}:{body_sha256}"


# ---- 状態ファイル ----
def empty_state():
    return {"version": 1, "known": {}, "last_reachable_at": None,
            "last_pull_attempt_at": None, "last_unreachable_at": None}


def load_state(path=STATE_PATH):
    p = Path(path)
    if not p.exists():
        return empty_state()
    st = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(st, dict) or not isinstance(st.get("known"), dict):
        raise ValueError("state shape invalid")
    base = empty_state()
    base.update(st)
    return base


def save_state(state, path=STATE_PATH):
    p = Path(path)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, sort_keys=True),
                   encoding="utf-8")
    os.replace(tmp, p)


# ---- transport (a_interface.py の _post と同じ proxy 3130 方式) ----
def _post_json(path, payload, timeout=30):
    """Return (status_or_None, resp_dict). status None = 到達不可。"""
    try:
        token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        return None, {"error": "token_missing"}
    if not token:
        return None, {"error": "token_missing"}
    req = urllib.request.Request(
        BASE + path, data=json.dumps(payload).encode("utf-8"),
        method="POST", headers={
            "Content-Type": "application/json",
            "Origin": ORIGIN,
            "X-DD-Push-Token": token,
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
        return None, {"error": type(e).__name__}


def _queued_from(resp):
    """PC応答から queued 一覧を取り出す。形の揺れ (queued/requests/素のlist) を吸収。"""
    if isinstance(resp, list):
        return resp
    if isinstance(resp, dict):
        for k in ("queued", "requests", "items"):
            if isinstance(resp.get(k), list):
                return resp[k]
    return None


def pull(transport=None):
    """PCから queued 一覧を取得。失敗時は例外でなく (None, detail) を返す。

    Returns (requests_list_or_None, detail_or_None).
    """
    transport = transport or _post_json
    try:
        status, resp = transport(PULL_PATH, {})
    except Exception as e:
        return None, type(e).__name__
    if status != 200:
        return None, f"status={status} error={(resp or {}).get('error')}"
    queued = _queued_from(resp)
    if queued is None:
        return None, "response_shape_invalid"
    return queued, None


# ---- 純粋判定 ----
def decide(requests, state, now=None):
    """新規 queued の判定。IOなし、入力 state は変更しない。

    Returns decision dict + "state" (seen を記録した新しい状態)。
    """
    now = now or _now()
    new_state = copy.deepcopy(state)
    known = new_state.setdefault("known", {})
    fresh, channel_map, held = [], {}, []
    # seen記録なしで delivered 報告された依頼 (sha不明の印) も除外する。
    delivered_rids = {v.get("request_id") for v in known.values()
                      if isinstance(v, dict) and v.get("status") == "delivered"
                      and v.get("body_sha256") == "*"}
    for r in requests or []:
        if not isinstance(r, dict):
            continue
        rid, sha = r.get("request_id"), r.get("body_sha256")
        recipient = r.get("recipient_id")
        if not (isinstance(rid, str) and rid and isinstance(sha, str) and sha
                and isinstance(recipient, str) and recipient):
            continue
        exp = r.get("expires_at")
        if isinstance(exp, (int, float)) and now.timestamp() >= exp:
            continue  # 期限切れは起こさない (PC側でも expired 表示になる)
        if recipient not in WAKE_RECIPIENTS:
            # 親がこのlocal hostでない宛先は代替配送しない。seenも付けず
            # queuedのまま親AIのpullに残す (何度見てもheld)。
            held.append({"request_id": rid, "case_id": r.get("case_id"),
                         "link_key": r.get("link_key"),
                         "recipient_id": recipient,
                         "parent": parent_for(recipient),
                         "route": "sd_to_parent_to_sub"})
            continue
        k = _key(rid, sha)
        if k in known or rid in delivered_rids:
            continue  # seen / delivered 報告済みは除外
        ch = channel_for(recipient)
        item = dict(r)
        item["notify_channel"] = ch
        fresh.append(item)
        channel_map[recipient] = ch
        known[k] = {"request_id": rid, "case_id": r.get("case_id"),
                    "link_key": r.get("link_key"), "body_sha256": sha,
                    "recipient_id": recipient, "status": "seen",
                    "first_seen_at": now.isoformat()}
    if not fresh:
        reason = "held_for_parent" if held else "no_new_requests"
        return {"decision": "silent", "reason": reason,
                "requests": [], "channel_map": {}, "claim": CLAIM,
                "held_for_parent": held, "state": new_state}
    return {"decision": "wake", "reason": "a_request_notify",
            "requests": fresh, "channel_map": channel_map, "claim": CLAIM,
            "held_for_parent": held, "state": new_state}


def pull_decide(transport=None, state_path=STATE_PATH, now=None):
    """pull + decide + 状態保存。dd_poll.py から呼ばれる入口。

    到達不可・状態破損でも例外を投げず silent を返す (既存pollを壊さない)。
    """
    now = now or _now()
    try:
        state = load_state(state_path)
    except Exception as e:
        return {"decision": "silent", "reason": "state_unreadable",
                "detail": type(e).__name__, "requests": [],
                "channel_map": {}, "claim": CLAIM}
    requests, detail = pull(transport)
    state["last_pull_attempt_at"] = now.isoformat()
    if requests is None:
        state["last_unreachable_at"] = now.isoformat()
        # last_reachable_at は保持 (最終到達時刻として残す)
        try:
            save_state(state, state_path)
        except Exception:
            pass
        return {"decision": "silent", "reason": "pull_unreachable",
                "detail": detail, "requests": [], "channel_map": {},
                "claim": CLAIM,
                "last_reachable_at": state.get("last_reachable_at")}
    state["last_reachable_at"] = now.isoformat()
    d = decide(requests, state, now=now)
    new_state = d.pop("state")
    new_state["last_pull_attempt_at"] = state["last_pull_attempt_at"]
    new_state["last_reachable_at"] = state["last_reachable_at"]
    new_state["last_unreachable_at"] = state.get("last_unreachable_at")
    try:
        save_state(new_state, state_path)
    except Exception as e:
        # seen を保存できないと次回も wake するが、通知を落とすよりよい。
        d["state_save_error"] = type(e).__name__
    d["last_reachable_at"] = new_state["last_reachable_at"]
    return d


# ---- PC へ報告 ----
def report(event, request_id, *, evidence_ref=None, recipient_id=None,
           body=None, reason=None, transport=None, state_path=STATE_PATH,
           now=None):
    """POST /api/a-requests/report。成功時のみローカル既知状態を更新する。"""
    if event not in ("delivered", "failed", "ack", "reply"):
        raise ValueError(f"unknown event {event}")
    payload = {"request_id": request_id, "event": event, "adapter": ADAPTER,
               "evidence_ref": evidence_ref, "recipient_id": recipient_id,
               "body": body, "reason": reason}
    transport = transport or _post_json
    try:
        status, resp = transport(REPORT_PATH, payload)
    except Exception as e:
        status, resp = None, {"error": type(e).__name__}
    ok = status == 200 and not (isinstance(resp, dict)
                                and resp.get("ok") is False)
    result = {"ok": ok, "event": event, "request_id": request_id,
              "status": status, "response": resp, "payload": payload}
    if not ok:
        return result
    now = now or _now()
    try:
        state = load_state(state_path)
        known = state.setdefault("known", {})
        keys = [k for k, v in known.items()
                if isinstance(v, dict) and v.get("request_id") == request_id]
        if event == "failed":
            # 既知を消して次回 pull で再 wake (再通知) できるようにする。
            for k in keys:
                del known[k]
        else:
            status_name = {"delivered": "delivered", "ack": "ack",
                           "reply": "replied"}[event]
            if keys:
                for k in keys:
                    known[k]["status"] = status_name
                    known[k]["evidence_ref"] = evidence_ref
                    known[k]["reported_at"] = now.isoformat()
            elif event == "delivered":
                # seen 記録が無くても delivered 除外を効かせる (sha不明の印)。
                known[_key(request_id, "*")] = {
                    "request_id": request_id, "body_sha256": "*",
                    "status": "delivered", "evidence_ref": evidence_ref,
                    "reported_at": now.isoformat()}
        save_state(state, state_path)
    except Exception as e:
        result["state_update_error"] = type(e).__name__
    return result


# ---- CLI ----
def main(argv=None, transport=None, state_path=STATE_PATH, stdin_text=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv[0] if argv else ""
    if cmd == "pull":
        d = pull_decide(transport=transport, state_path=state_path)
        print(json.dumps(d, ensure_ascii=False))
        return 0
    if cmd in ("report-delivered", "report-failed",
               "report-ack", "report-reply"):
        event = cmd.removeprefix("report-")
        args = argv[1:]
        body = None
        if event in ("ack", "reply"):
            if len(args) < 3:
                print(json.dumps({"ok": False, "error":
                      f"usage: {cmd} <request_id> <recipient_id> <evidence_ref> (body on stdin)"}))
                return 2
            rid, recipient = args[0], args[1]
            evidence = " ".join(args[2:])
            body = stdin_text if stdin_text is not None else sys.stdin.read()
            body = body.strip() or None
            if event == "reply" and not body:
                print(json.dumps({"ok": False, "error": "reply body required on stdin"}))
                return 2
            r = report(event, rid, evidence_ref=evidence,
                       recipient_id=recipient, body=body,
                       transport=transport, state_path=state_path)
        elif event == "delivered":
            if len(args) < 2:
                print(json.dumps({"ok": False, "error":
                      "usage: report-delivered <request_id> <evidence_ref>"}))
                return 2
            r = report(event, args[0], evidence_ref=" ".join(args[1:]),
                       transport=transport, state_path=state_path)
        else:  # failed
            if len(args) < 2:
                print(json.dumps({"ok": False, "error":
                      "usage: report-failed <request_id> <reason>"}))
                return 2
            reason = " ".join(args[1:])
            # PC側は reason を読む。evidence_ref/body にも同値を入れ、
            # どの欄を見ても失敗理由が残るようにする。
            r = report(event, args[0], evidence_ref=reason, body=reason,
                       reason=reason, transport=transport,
                       state_path=state_path)
        print(json.dumps(r, ensure_ascii=False))
        return 0 if r["ok"] else 1
    print(json.dumps({"ok": False, "error":
          "usage: pull | report-delivered | report-failed | report-ack | report-reply"}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
