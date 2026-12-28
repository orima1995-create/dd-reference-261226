#!/usr/bin/env python3
"""親AIの認可接続: 秘密を貼らずに登録する (公開鍵登録方式)。

共有秘密トークンは誰かへ渡す必要があり、その受け渡し自体が漏洩経路になる。
この方式では親AIが自分のホストで鍵ペアを生成し、秘密鍵はそのホストから
出さない。登録するのは公開鍵JSONだけなので、チャット/GitHub/メールへ
貼っても秘密にならない。ownerは fingerprint を目視確認してから登録する。

親AI側 (親AIが自分のホストで実行):
  python3 parent_enroll.py keygen --dir ~/.a-parent \
      --recipients parent-coordinator,seat-1,...,seat-6
  -> ~/.a-parent/parent_private.pem (0600, 外へ出さない)
     ~/.a-parent/parent_registration.json (公開鍵のみ、貼ってよい)
  registration JSON と fingerprint を owner へ送る。

owner側 (PC/ベルが実行、fingerprint一致を確認してから):
  python3 parent_enroll.py register --root <PCのsandboxフォルダ> \
      --registration parent_registration.json \
      --expect-fingerprint <親が提示したfingerprint>
  -> <root>/a_parent_keys.json へ追記/更新 (公開鍵のみ)

親AI側の接続確認と実pull/report:
  python3 parent_enroll.py pull --dir ~/.a-parent \
      --base https://<a-window-host>:<port>
  python3 parent_enroll.py report --dir ~/.a-parent --base <同上> \
      --request-id <id> --case-id <case> --event delivered \
      --evidence-ref <DMメッセージID>

署名: RSA-3072 / RSASSA-PKCS1-v1_5 / SHA-256。
canonical = "A-PARENT-V1\nPOST\n<path>\n<unix_ts>\n<nonce>\n<sha256hex(body)>"
ヘッダ: X-Parent-Key-Id / X-Parent-Timestamp / X-Parent-Nonce /
        X-Parent-Signature (base64)
サーバ側は時刻窓300秒 + nonce再利用拒否でリプレイを止める。
鍵生成/署名は openssl コマンドを使う (追加ライブラリ不要)。
"""
import argparse
import base64
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ALG = "rsa-sha256-pkcs1v15"
KEYS_NAME = "a_parent_keys.json"


def fingerprint(n_hex, e):
    raw = bytes.fromhex(n_hex)
    return hashlib.sha256(raw + b":" + str(e).encode()).hexdigest()


def key_id_of(n_hex, e):
    return "parent-" + fingerprint(n_hex, e)[:16]


def _openssl(args, inp=None):
    p = subprocess.run(["openssl"] + args, input=inp,
                       capture_output=True)
    if p.returncode != 0:
        raise SystemExit("openssl failed: " +
                         p.stderr.decode("utf-8", "replace")[:400])
    return p.stdout


def public_numbers(priv_pem: Path):
    out = _openssl(["rsa", "-in", str(priv_pem), "-modulus", "-noout",
                    "-text"]).decode()
    n_hex = None
    e = None
    for line in out.splitlines():
        if line.startswith("Modulus="):
            n_hex = line.split("=", 1)[1].strip().lower()
        if "publicExponent:" in line:
            e = int(line.split("publicExponent:")[1].split("(")[0].strip())
    if not n_hex or not e:
        raise SystemExit("could not read public numbers")
    return n_hex, e


def cmd_keygen(a):
    d = Path(a.dir).expanduser()
    d.mkdir(parents=True, exist_ok=True)
    priv = d / "parent_private.pem"
    if priv.exists() and not a.force:
        raise SystemExit(f"{priv} exists; use --force to rotate "
                         "(old key must be revoked owner-side)")
    _openssl(["genpkey", "-algorithm", "RSA", "-pkeyopt",
              "rsa_keygen_bits:3072", "-out", str(priv)])
    os.chmod(priv, 0o600)
    n_hex, e = public_numbers(priv)
    reg = {
        "kind": "a-parent-registration-v1",
        "alg": ALG,
        "key_id": key_id_of(n_hex, e),
        "fingerprint_sha256": fingerprint(n_hex, e),
        "n_hex": n_hex,
        "e": e,
        "recipients": [r.strip() for r in a.recipients.split(",")
                       if r.strip()],
        "label": a.label,
    }
    (d / "parent_registration.json").write_text(
        json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: reg[k] for k in
                      ("key_id", "fingerprint_sha256", "recipients",
                       "label")}, ensure_ascii=False, indent=2))
    print(f"registration (public, safe to paste): "
          f"{d / 'parent_registration.json'}")
    print("private key stays on this host; never paste/send it.")


def load_registration(path):
    reg = json.loads(Path(path).read_text(encoding="utf-8"))
    if reg.get("kind") != "a-parent-registration-v1" or \
            reg.get("alg") != ALG:
        raise SystemExit("not an a-parent registration")
    n_hex = str(reg["n_hex"]).lower()
    e = int(reg["e"])
    if len(bytes.fromhex(n_hex)) < 256 or e < 3 or e % 2 == 0:
        raise SystemExit("key too small or bad exponent")
    if reg.get("fingerprint_sha256") != fingerprint(n_hex, e) or \
            reg.get("key_id") != key_id_of(n_hex, e):
        raise SystemExit("fingerprint/key_id mismatch in registration")
    return reg


def cmd_register(a):
    reg = load_registration(a.registration)
    if a.expect_fingerprint.replace(":", "").lower() != \
            reg["fingerprint_sha256"]:
        raise SystemExit("fingerprint does not match owner-confirmed value; "
                         "not registering")
    root = Path(a.root)
    keys_path = root / KEYS_NAME
    data = {"keys": []}
    if keys_path.exists():
        data = json.loads(keys_path.read_text(encoding="utf-8"))
    entry = {**reg, "enabled": True,
             "registered_at": int(time.time())}
    data["keys"] = [k for k in data.get("keys", [])
                    if k.get("key_id") != reg["key_id"]] + [entry]
    tmp = keys_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                   encoding="utf-8")
    tmp.replace(keys_path)
    print(json.dumps({"registered": reg["key_id"],
                      "fingerprint_sha256": reg["fingerprint_sha256"],
                      "recipients": reg["recipients"]},
                     ensure_ascii=False))


def cmd_revoke(a):
    root = Path(a.root)
    keys_path = root / KEYS_NAME
    data = json.loads(keys_path.read_text(encoding="utf-8"))
    hit = False
    for k in data.get("keys", []):
        if k.get("key_id") == a.key_id:
            k["enabled"] = False
            hit = True
    if not hit:
        raise SystemExit("key_id not found")
    keys_path.write_text(json.dumps(data, ensure_ascii=False, indent=2),
                         encoding="utf-8")
    print(json.dumps({"revoked": a.key_id}))


def sign(priv: Path, canonical: bytes) -> str:
    sig = _openssl(["dgst", "-sha256", "-sign", str(priv)], inp=canonical)
    return base64.b64encode(sig).decode()


def signed_post(a, path, payload):
    d = Path(a.dir).expanduser()
    priv = d / "parent_private.pem"
    reg = load_registration(d / "parent_registration.json")
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    ts = str(int(time.time()))
    nonce = secrets.token_hex(16)
    canonical = "\n".join([
        "A-PARENT-V1", "POST", path, ts, nonce,
        hashlib.sha256(body).hexdigest()]).encode()
    req = urllib.request.Request(
        a.base.rstrip("/") + path, data=body, method="POST",
        headers={
            "Content-Type": "application/json",
            "Origin": a.base.rstrip("/"),
            "X-Parent-Key-Id": reg["key_id"],
            "X-Parent-Timestamp": ts,
            "X-Parent-Nonce": nonce,
            "X-Parent-Signature": sign(priv, canonical),
        })
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            print(r.read().decode("utf-8"))
    except urllib.error.HTTPError as ex:
        print(ex.read().decode("utf-8", "replace"))
        raise SystemExit(f"HTTP {ex.code}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keygen")
    k.add_argument("--dir", default="~/.a-parent")
    k.add_argument("--recipients", required=True)
    k.add_argument("--label", default="parent")
    k.add_argument("--force", action="store_true")
    k.set_defaults(fn=cmd_keygen)
    r = sub.add_parser("register")
    r.add_argument("--root", required=True)
    r.add_argument("--registration", required=True)
    r.add_argument("--expect-fingerprint", required=True)
    r.set_defaults(fn=cmd_register)
    v = sub.add_parser("revoke")
    v.add_argument("--root", required=True)
    v.add_argument("--key-id", required=True)
    v.set_defaults(fn=cmd_revoke)
    for name, path in (("pull", "/api/a-requests/pull"),
                       ("report", "/api/a-requests/report")):
        s = sub.add_parser(name)
        s.add_argument("--dir", default="~/.a-parent")
        s.add_argument("--base", required=True)
        if name == "report":
            s.add_argument("--request-id", required=True)
            s.add_argument("--case-id")
            s.add_argument("--recipient-id")
            s.add_argument("--event", required=True,
                           choices=["delivered", "ack", "reply", "failed"])
            s.add_argument("--body")
            s.add_argument("--evidence-ref")
            s.add_argument("--reason")
        s.set_defaults(fn=lambda a, path=path, name=name:
                       signed_post(a, path, {} if name == "pull" else {
                           "request_id": a.request_id,
                           "case_id": a.case_id,
                           "recipient_id": a.recipient_id,
                           "event": a.event, "body": a.body,
                           "evidence_ref": a.evidence_ref,
                           "reason": a.reason}))
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
