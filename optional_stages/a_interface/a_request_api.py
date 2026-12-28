"""A指示欄 API (PC side). Thin logic over notify_approval.Service.

Trust model:
- Owner routes (create/list/decide/approval-request) are only called by the
  private-network server after owner-identity + Origin + CSRF checks.
  That verified owner identity is what makes decide() a formal approval;
  this module never upgrades a self-declared answer by itself.
- Program routes (pull/report) require the a_interface_token.txt token
  (constant-time compare), same trust as the DD view receiver.
  Reports record adapter delivery/ack/reply only: identity_verified is
  always False on this route, so 本人受領 is never claimed here.
- Recipients are an allowlist. Notification channel mapping lives on the
  local host side (a_notify_channel.py); this module only queues.
"""
import base64
import hashlib
import hmac
import json
import re
import time
from pathlib import Path

try:
    import notify_approval as na
except Exception:  # server must still start; routes return 503
    na = None

RECIPIENTS = {
    "parent-coordinator": "親統括",
    "seat-1": "担当1",
    "seat-2": "担当2",
    "seat-3": "担当3",
    "seat-4": "担当4",
    "seat-5": "担当5",
    "seat-6": "担当6",
    "peer": "peer",
    "self": "self",
}
TOKEN_NAME = "a_interface_token.txt"
# 親AI専用トークン (任意)。置くと親は自担当宛のpull/reportだけ可能。
# 値は所有者がPCと親AIの秘密保管へ直接登録し、GitHub/チャットへ載せない。
PARENT_TOKEN_NAME = "a_parent_token.txt"
# 親AI公開鍵登録 (推奨)。親が自ホストで鍵生成し公開鍵だけ登録するので、
# 秘密をチャット/GitHub/メールで渡す必要がない。parent_enroll.py 参照。
PARENT_KEYS_NAME = "a_parent_keys.json"
PARENT_NONCES_NAME = "a_parent_nonces.json"
PARENT_SIG_WINDOW = 300  # seconds
PARENT_RECIPIENTS = {"parent-coordinator"} | {f"seat-{i}" for i in range(1, 7)}
LEDGER_NAME = "a_request_ledger.jsonl"
OUTBOX_NAME = "a_request_outbox"

_api = None


def get_api(root):
    global _api
    if _api is None:
        _api = Api(root)
    return _api


def link_key(r):
    """既存個人DMの案件と担当を一意に紐付けるキー。
    同じcase_idでも担当が違えば別、同じ担当・案件でも依頼ごとに別。"""
    return f"{r.get('case_id')}:{r.get('recipient_id')}:{r.get('request_id')}"


class Api:
    def __init__(self, root):
        self.root = Path(root)
        self._svc = None

    def svc(self):
        if na is None:
            raise RuntimeError("notify_approval unavailable")
        if self._svc is None:
            self._svc = na.Service(self.root / LEDGER_NAME,
                                   self.root / OUTBOX_NAME)
        return self._svc

    def _token_matches(self, name, header):
        try:
            token = (self.root / name).read_text(
                encoding="utf-8").strip()
        except OSError:
            return False
        return bool(token and header
                    and hmac.compare_digest(token, header.strip()))

    def token_role(self, header):
        """parent=親AI専用 (自担当宛のみ) / program=自ホスト側プログラム。"""
        if self._token_matches(PARENT_TOKEN_NAME, header):
            return "parent"
        if self._token_matches(TOKEN_NAME, header):
            return "program"
        return None

    def token_ok(self, header):
        return self.token_role(header) is not None

    def signed_parent(self, headers, path, body):
        """公開鍵登録済み親AIの署名検証。戻り値=(role, recipients) or None。

        headers: 小文字キーdict。canonicalは parent_enroll.py と一致させる。
        時刻窓300秒 + nonce再利用拒否。登録鍵のrecipientsは
        PARENT_RECIPIENTS の部分集合でなければ使わない (登録側の誤りを
        認可拡大にしない)。
        """
        try:
            key_id = headers["x-parent-key-id"]
            ts = int(headers["x-parent-timestamp"])
            nonce = headers["x-parent-nonce"]
            sig = base64.b64decode(headers["x-parent-signature"],
                                   validate=True)
        except Exception:
            return None
        if abs(time.time() - ts) > PARENT_SIG_WINDOW:
            return None
        if not re.fullmatch(r"[0-9a-f]{16,64}", nonce or ""):
            return None
        try:
            data = json.loads((self.root / PARENT_KEYS_NAME).read_text(
                encoding="utf-8"))
        except Exception:
            return None
        entry = next((k for k in data.get("keys", [])
                      if k.get("key_id") == key_id and k.get("enabled")),
                     None)
        if entry is None or entry.get("alg") != "rsa-sha256-pkcs1v15":
            return None
        recipients = set(entry.get("recipients") or [])
        if not recipients or not recipients <= PARENT_RECIPIENTS:
            return None
        try:
            n = int(entry["n_hex"], 16)
            e = int(entry["e"])
        except Exception:
            return None
        if n.bit_length() < 2048 or e < 3 or e % 2 == 0:
            return None
        canonical = "\n".join([
            "A-PARENT-V1", "POST", path, str(ts), nonce,
            hashlib.sha256(body).hexdigest()]).encode()
        digest = hashlib.sha256(canonical).digest()
        # RSASSA-PKCS1-v1_5 verify (stdlibのみ)
        klen = (n.bit_length() + 7) // 8
        if len(sig) != klen:
            return None
        em = pow(int.from_bytes(sig, "big"), e, n).to_bytes(klen, "big")
        prefix = bytes.fromhex("3031300d060960864801650304020105000420")
        expected_tail = b"\x00" + prefix + digest
        if not em.startswith(b"\x00\x01") or \
                not em.endswith(expected_tail):
            return None
        padding = em[2:-len(expected_tail)]
        if len(padding) < 8 or padding != b"\xff" * len(padding):
            return None
        # nonce再利用拒否 (検証成功後にだけ記録し、窓の外は掃除)
        nonce_path = self.root / PARENT_NONCES_NAME
        try:
            seen = json.loads(nonce_path.read_text(encoding="utf-8"))
            if not isinstance(seen, dict):
                seen = {}
        except Exception:
            seen = {}
        now = int(time.time())
        seen = {k: v for k, v in seen.items()
                if isinstance(v, int) and now - v <= PARENT_SIG_WINDOW}
        tag = f"{key_id}:{nonce}"
        if tag in seen:
            return None
        seen[tag] = now
        try:
            tmp = nonce_path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(seen), encoding="utf-8")
            tmp.replace(nonce_path)
        except OSError:
            return None
        return ("parent", recipients)

    # ---- owner routes (identity verified by caller) ----
    def create(self, data):
        if not isinstance(data, dict):
            raise na.NAError("body must be object")
        recipient = data.get("recipient_id")
        if recipient not in RECIPIENTS:
            raise na.NAError("recipient not in allowlist")
        svc = self.svc()
        result = svc.confirm_request(
            recipient_id=recipient,
            title=data.get("title"),
            body=data.get("body"),
            sender_label="human-owner",
            case_id=data.get("case_id"),
            requires_approval=bool(data.get("requires_approval")),
            idempotency_key=data.get("idempotency_key"),
        )
        # Queue notification for the local host channel program. Idempotent replay
        # of confirm returns the same request; notify only from confirmed.
        current = svc.get(result["request_id"])
        if current["state"] == "confirmed":
            note = svc.notify(result["request_id"],
                              channel="muse-mail-hook")
            result = {**result, "notification": note["notification"],
                      "channel": note["channel"]}
        else:
            result = {**result, "state": current["state"],
                      "notification": (current.get("notification")
                                       or {}).get("status")}
        result["case_id"] = current.get("case_id")
        result["link_key"] = link_key(current)
        result["claim"] = ("confirmed_and_queued_only_not_delivered_"
                           "not_person_receipt")
        return result

    def list_requests(self, limit=20):
        reqs = self.svc().list()
        reqs.sort(key=lambda r: r.get("expires_at") or 0, reverse=True)
        out = []
        for r in reqs[:limit]:
            out.append({
                "request_id": r["request_id"],
                "case_id": r.get("case_id"),
                "case_id_derived": bool(r.get("case_id_derived")),
                "link_key": link_key(r),
                "recipient_id": r["recipient_id"],
                "recipient_label": RECIPIENTS.get(r["recipient_id"],
                                                  r["recipient_id"]),
                "title": r["title"], "body": r["body"],
                "body_sha256": r["body_sha256"],
                "state": r["state"],
                "requires_approval": r.get("requires_approval", False),
                "expires_at": r.get("expires_at"),
                "notification": r.get("notification"),
                "delivery": r.get("delivery"),
                "ack": r.get("ack"),
                "reply": r.get("reply"),
                "approval": r.get("approval"),
                "answers": r.get("answers", []),
                "claim": ("adapter_records_only_not_person_delivery_"
                          "not_read_receipt"),
            })
        return {"requests": out}

    def approval_request(self, data):
        svc = self.svc()
        return svc.request_approval(
            data.get("request_id"),
            reason=data.get("reason") or "A指示欄からの承認依頼",
            approver_id="human-owner")

    def decide(self, data):
        # Caller verified Tailscale owner identity + CSRF. Only then is
        # identity_verified=True legitimate for the designated approver.
        svc = self.svc()
        return svc.decide(
            data.get("request_id"),
            decision=data.get("decision"),
            approver_id="human-owner",
            scope_sha256=data.get("scope_sha256"),
            identity_verified=True,
            idempotency_key=data.get("idempotency_key"))

    # ---- program routes (token) ----
    def pull(self, role="program", recipients=None):
        out = []
        for r in self.svc().list():
            if role == "parent" and r["recipient_id"] not in \
                    (recipients or PARENT_RECIPIENTS):
                continue
            note = r.get("notification") or {}
            if note.get("status") == "queued" and r["state"] in (
                    "notified", "approval_pending"):
                out.append({
                    "request_id": r["request_id"],
                    "case_id": r.get("case_id"),
                    "case_id_derived": bool(r.get("case_id_derived")),
                    "link_key": link_key(r),
                    "recipient_id": r["recipient_id"],
                    "state": r["state"],
                    "title": r["title"], "body": r["body"],
                    "body_sha256": r["body_sha256"],
                    "requires_approval": r.get("requires_approval", False),
                    "expires_at": r.get("expires_at"),
                    "channel": note.get("channel"),
                })
        return {"queued": out}

    def report(self, data, role="program", recipients=None):
        if not isinstance(data, dict):
            raise na.NAError("body must be object")
        svc = self.svc()
        rid = data.get("request_id")
        event = data.get("event")
        # case_idが来たら案件の取り違えをここで止める (省略時は従来互換)。
        current = svc.get(rid)
        if role == "parent" and \
                current.get("recipient_id") not in \
                (recipients or PARENT_RECIPIENTS):
            raise na.Conflict("parent token cannot report other recipients")
        if data.get("case_id") is not None and \
                data.get("case_id") != current.get("case_id"):
            raise na.Conflict("report case_id does not match request case_id")
        if event == "delivered":
            out = svc.mark_delivered(
                rid, adapter=data.get("adapter") or "muse-mail-hook",
                evidence_ref=data.get("evidence_ref"),
                identity_verified=False)
            return {**out, "case_id": current.get("case_id"),
                    "link_key": link_key(current),
                    "recipient_id": current.get("recipient_id")}
        if event == "failed":
            fn = getattr(svc, "notify_failed", None)
            if fn is None:
                raise na.NAError("notify_failed unavailable")
            return fn(rid, reason=data.get("reason") or "delivery failed")
        if event == "ack":
            out = svc.acknowledge(
                rid, recipient_id=data.get("recipient_id"),
                evidence_ref=data.get("evidence_ref"),
                identity_verified=False, case_id=data.get("case_id"),
                idempotency_key=data.get("idempotency_key"))
            return {**out, "case_id": current.get("case_id"),
                    "link_key": link_key(current),
                    "recipient_id": current.get("recipient_id")}
        if event == "reply":
            out = svc.reply(
                rid, recipient_id=data.get("recipient_id"),
                body=data.get("body"), case_id=data.get("case_id"),
                evidence_ref=data.get("evidence_ref"),
                identity_verified=False)
            return {**out, "case_id": current.get("case_id"),
                    "link_key": link_key(current),
                    "recipient_id": current.get("recipient_id")}
        raise na.NAError("unknown report event")
