#!/usr/bin/env python3
"""A指示欄/担当adapter向けHTTP境界。127.0.0.1のみ、要トークン。
identity_verified はこのサーバでは常に False(自己申告を正式承認にしない)。
正式承認は、本人認証を持つ上位経路が Service.decide(identity_verified=True) を呼ぶ形。
"""
import json, os, secrets, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from notify_approval import Service, NAError

TOKEN = os.environ.get("NOTIFY_APPROVAL_TOKEN") or secrets.token_urlsafe(32)
SVC = Service(Path(__file__).parent/"ledger.jsonl")
ROUTES = {
 "/api/requests": lambda d: SVC.confirm_request(**d),
 "/api/notify": lambda d: SVC.notify(d.pop("request_id"), **d),
 "/api/delivered": lambda d: SVC.mark_delivered(d.pop("request_id"), **d),
 "/api/ack": lambda d: SVC.acknowledge(d.pop("request_id"), **d),
 "/api/reply": lambda d: SVC.reply(d.pop("request_id"), **d),
 "/api/approval/request": lambda d: SVC.request_approval(d.pop("request_id"), **d),
 "/api/approval/answer": lambda d: SVC.record_answer(d.pop("request_id"), **d),
 # 未認証経路なので decide は回答記録に落ちる(正式承認にならない)
 "/api/approval/decide": lambda d: SVC.decide(d.pop("request_id"), identity_verified=False, **d),
 "/api/cancel": lambda d: SVC.cancel(d.pop("request_id"), **d),
}
class H(BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def _send(self,obj,code=200):
        b=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(b))); self.end_headers(); self.wfile.write(b)
    def _auth(self):
        host=self.headers.get("Host","")
        if host.split(":")[0] not in ("127.0.0.1","localhost","[::1]"):
            self._send({"error":"host not allowed"},403); return False
        if self.headers.get("Authorization")!=f"Bearer {TOKEN}":
            self._send({"error":"unauthorized"},401); return False
        return True
    def do_GET(self):
        if not self._auth(): return
        if self.path=="/api/requests": return self._send({"requests":SVC.list()})
        if self.path.startswith("/api/requests/"):
            try: return self._send(SVC.get(self.path.split("/",3)[3]))
            except NAError as e: return self._send({"error":str(e)},e.status)
        self._send({"error":"not found"},404)
    def do_POST(self):
        if not self._auth(): return
        if self.path not in ROUTES: return self._send({"error":"not found"},404)
        if "application/json" not in (self.headers.get("Content-Type") or ""):
            return self._send({"error":"content-type must be application/json"},415)
        n=int(self.headers.get("Content-Length") or 0)
        if n>65536: return self._send({"error":"too large"},413)
        try:
            d=json.loads(self.rfile.read(n) or b"{}")
            if not isinstance(d,dict): raise NAError("body must be object")
            d.pop("identity_verified",None)  # 持ち込み不可
            return self._send(ROUTES[self.path](d))
        except NAError as e: return self._send({"error":str(e)},e.status)
        except Exception as e: return self._send({"error":f"invalid: {type(e).__name__}"},400)
if __name__=="__main__":
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8799
    print(f"listening 127.0.0.1:{port} token={'(env)' if os.environ.get('NOTIFY_APPROVAL_TOKEN') else TOKEN}")
    HTTPServer(("127.0.0.1",port),H).serve_forever()
