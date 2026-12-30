"""Optional DW notification sender. One queue, recipient and state file per worker."""
import argparse
import hashlib
import json
import os
import sys
import time
import tempfile
import urllib.request
from pathlib import Path

MCP_URL = "https://mcp.ando.so/mcp"
LEASE_SECONDS = 900
MAX_SEND_PER_RUN = 3


def load_key():
    if os.environ.get("ANDO_CREDENTIAL_FILE"):
        path = Path(os.environ["ANDO_CREDENTIAL_FILE"]).expanduser()
        return json.loads(path.read_text(encoding="utf-8"))["api_key"]
    return os.environ["ANDO_API_KEY"]


def fingerprint(item):
    raw = f"{item.get('id','')}|{item.get('revision','')}|{item.get('body_sha256','')}"
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def decide(items, state, now):
    seen = state.get("seen", {})
    pending = state.get("pending", {})
    batch, reasons, selected = [], [], set()
    for item in items:
        uid = item["id"]
        if not isinstance(uid, str) or not uid.strip():
            raise ValueError("invalid id")
        fp = fingerprint(item)
        exp = item.get("expires_at")
        if item.get("status") != "pending":
            why = "skip_status"
        elif item.get("kind") not in ("new", "artifact", "deadline", "approval"):
            why = "skip_kind"
        elif exp is not None and now >= exp:
            why = "skip_expired"
        elif fp in pending or any(p["id"] == uid for p in pending.values()):
            why = "hold_unconfirmed"
        elif fp in seen and now - seen[fp] < LEASE_SECONDS:
            why = "skip_duplicate_lease"
        elif fp in selected:
            why = "skip_batch_duplicate"
        elif len(batch) >= MAX_SEND_PER_RUN:
            why = "defer_limit"
        else:
            selected.add(fp)
            batch.append(item)
            why = "notify"
        reasons.append((uid, why))
    return batch, reasons


def parse_response(text, req_id):
    try:
        frames = [json.loads(text)]
    except json.JSONDecodeError:
        frames = [json.loads(line[5:]) for line in text.splitlines()
                  if line.startswith("data:") and line[5:].strip() not in ("", "[DONE]")]
    for frame in frames:
        if not isinstance(frame, dict) or frame.get("id") != req_id:
            continue
        result = frame.get("result")
        if "error" in frame or not isinstance(result, dict) or result.get("isError"):
            raise ValueError("RPC or tool error")
        return result
    raise ValueError("no matching RPC result")


def mcp_call(key, method, params, req_id=1, timeout=30):
    body = json.dumps({"jsonrpc": "2.0", "id": req_id, "method": method, "params": params}).encode()
    req = urllib.request.Request(MCP_URL, data=body, method="POST", headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        text = r.read().decode()
    return parse_response(text, req_id)


def send_dm(key, member_id, text, idempotency_key):
    mcp_call(key, "initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
             "clientInfo": {"name": "your-controller", "version": "0.1"}})
    return mcp_call(key, "tools/call", {"name": "send_message", "arguments": {"request": {
        "kind": "direct", "member_ids": [member_id], "markdown_content": text,
        "idempotency_key": idempotency_key}}}, req_id=2)


def receipt(result):
    value = result.get("structuredContent", result)
    if value is result and "content" in result:
        value = json.loads(result["content"][0]["text"])
    if not isinstance(value, dict) or value.get("ok", True) is not True or value.get("error"):
        raise ValueError("negative receipt")
    mid = value.get("message_id")
    if not isinstance(mid, str) or not mid.strip():
        raise ValueError("missing message_id")
    return mid


def save(path, state):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as stream:
        json.dump(state, stream)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(stream.name, path)


def run(args, path):
    items = json.loads(Path(args.queue).read_text(encoding="utf-8"))["items"]
    if not isinstance(items, list):
        raise ValueError("items must be an array")
    state = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(state, dict) or any(not isinstance(state.get(k, {}), dict)
                                          for k in ("pending", "seen", "receipts")):
        raise ValueError("invalid state")
    if state.get("recipient") and args.member_id and state["recipient"] != args.member_id:
        raise ValueError("wrong recipient for state")
    batch, reasons = decide(items, state, time.time())
    print(json.dumps({"notify": [it["id"] for it in batch], "reasons": reasons}))
    if args.dry_run:
        return 0
    if state.get("pending"):
        print("HOLD: reconcile pending receipts", file=sys.stderr)
    if not batch:
        return 2 if state.get("pending") else 0
    key = load_key()
    if not isinstance(key, str) or not key.strip():
        raise ValueError("missing key")
    state["recipient"] = args.member_id
    for it in batch:
        fp = fingerprint(it)
        token = f"yc-{fp}-{int(time.time())//LEASE_SECONDS}"
        text = f"[Your Controller] {it['kind']}: {it.get('title', it['id'])}"
        state.setdefault("pending", {})[fp] = {"id": it["id"], "key": token}
        save(path, state)
        try:
            mid = receipt(send_dm(key, args.member_id, text, token))
        except Exception:
            print("HOLD: delivery unconfirmed", it["id"], file=sys.stderr)
            return 2
        state.setdefault("seen", {})[fp] = time.time()
        state.setdefault("receipts", {})[fp] = mid
        del state["pending"][fp]
        save(path, state)
        print("sent:", it["id"], mid)
    return 2 if state["pending"] else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--queue", required=True)
    ap.add_argument("--state", default=str(Path(__file__).with_name("state.json")))
    ap.add_argument("--member-id")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    path = Path(args.state).resolve()
    if path == Path(args.queue).resolve():
        ap.error("queue and state must differ")
    if args.dry_run:
        return run(args, path)
    if not args.member_id:
        ap.error("--member-id required")
    lock = Path(str(path) + ".lock")
    try:
        lock.mkdir()
    except FileExistsError:
        print("HOLD: active or interrupted sender", file=sys.stderr)
        return 2
    try:
        return run(args, path)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    sys.exit(main())
