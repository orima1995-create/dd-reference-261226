"""Program-only DD view receiver (PC side). No AI in the loop.

The VM poller program POSTs the display-only dd_signal_view.json bytes to
/api/dd-signal-view-push on the existing private-network server (127.0.0.1 bind,
exposed to the private-network only via private-network serve). This module validates
and atomically installs that one file, with a verified backup first.

Trust: a 256-bit token in a_interface_token.txt next to this file, compared
in constant time, plus private-network-only exposure. The payload is display
data only: schema/view_only are enforced, size is capped, the SHA-256
header must match the body, and nothing in the payload is executed,
interpreted as an instruction, or treated as approval/receipt.
"""
import hashlib, hmac, json, os, shutil
from datetime import datetime
from pathlib import Path

MAX_BODY = 1048576
VIEW_NAME = "dd_signal_view.json"
TOKEN_NAME = "a_interface_token.txt"


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def handle_push(root, body, token_header, sha_header):
    """Return (http_status, dict). Pure file operation under root."""
    root = Path(root)
    try:
        token = (root / TOKEN_NAME).read_text(encoding="utf-8").strip()
    except OSError:
        return 503, {"ok": False, "error": "receiver_not_configured"}
    if not token or not token_header or not hmac.compare_digest(
            token, token_header.strip()):
        return 403, {"ok": False, "error": "bad_token"}
    if not isinstance(body, (bytes, bytearray)) or not 1 <= len(body) <= MAX_BODY:
        return 413, {"ok": False, "error": "size"}
    body = bytes(body)
    target_sha = _sha(body)
    if not sha_header or not hmac.compare_digest(target_sha, sha_header.strip().lower()):
        return 400, {"ok": False, "error": "sha_mismatch"}
    try:
        d = json.loads(body.decode("utf-8", "strict"))
    except Exception:
        return 400, {"ok": False, "error": "not_json"}
    if (type(d) is not dict or d.get("schema") != "direct-signal-view-v1"
            or d.get("view_only") is not True
            or d.get("authoritative") is True
            or any(k in d and type(d[k]) is not list
                   for k in ("signals", "feeds", "observations"))):
        return 400, {"ok": False, "error": "schema"}
    dest = root / VIEW_NAME
    before_sha = None
    backup_path = None
    if dest.is_file():
        before_sha = _sha(dest.read_bytes())
        if before_sha == target_sha:
            return 200, {"ok": True, "already": True,
                         "pc_sha256_before": before_sha,
                         "pc_sha256_after": target_sha,
                         "backup_path": None, "bytes": len(body)}
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        for i in range(100):
            bdir = root / ("backup-dd-reflect-" + stamp
                           + ("" if i == 0 else "-%d" % i))
            try:
                bdir.mkdir()
                break
            except FileExistsError:
                continue
        else:
            return 500, {"ok": False, "error": "backup_dir"}
        backup = bdir / VIEW_NAME
        shutil.copyfile(dest, backup)
        if _sha(backup.read_bytes()) != before_sha:
            return 500, {"ok": False, "error": "backup_verify"}
        backup_path = str(backup)
    tmp = root / (VIEW_NAME + ".push-tmp")
    tmp.write_bytes(body)
    if _sha(tmp.read_bytes()) != target_sha:
        tmp.unlink(missing_ok=True)
        return 500, {"ok": False, "error": "tmp_verify"}
    os.replace(tmp, dest)
    after_sha = _sha(dest.read_bytes())
    if after_sha != target_sha:
        return 500, {"ok": False, "error": "readback_mismatch",
                     "pc_sha256_before": before_sha,
                     "pc_sha256_after": after_sha,
                     "backup_path": backup_path}
    return 200, {"ok": True, "already": False,
                 "pc_sha256_before": before_sha,
                 "pc_sha256_after": after_sha,
                 "backup_path": backup_path, "bytes": len(body)}
