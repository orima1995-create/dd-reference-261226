#!/usr/bin/env python3
"""通知・承認と A指示→担当配送→受領→返信 の台帳コア。

主張上限:
- 通知 queued/sent は adapter の受理まで。本人到達ではない。
- 受領 acknowledged は担当側 adapter が返した受領記録まで。本人性は別途認証が要る。
- 承認 approved は、信頼済み認証文脈(identity_verified=True)で来た承認だけ。
  自己申告の回答は answer_recorded に留め、正式承認に格上げしない。
状態は追記専用 JSONL 台帳(hash chain)から再構成する。AI不使用で回せる。
"""
import hashlib, json, os, re, secrets, threading, time
from pathlib import Path

ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,127}$")
STATES = ["confirmed","notified","delivered","acknowledged","replied",
          "approval_pending","approved","rejected","expired","cancelled"]
# 許可遷移。replied/approved等は終端寄りだが、承認は返信前後どちらでも来うる。
TRANSITIONS = {
 "confirmed": {"notified","approval_pending","cancelled","expired"},
 "notified": {"delivered","approval_pending","cancelled","expired"},
 "delivered": {"acknowledged","approval_pending","cancelled","expired"},
 "acknowledged": {"replied","approval_pending","cancelled","expired"},
 "replied": {"approval_pending","approved","rejected"},
 "approval_pending": {"approved","rejected","expired","cancelled","replied"},
 "approved": set(), "rejected": set(), "expired": set(), "cancelled": set(),
}

class NAError(Exception):
    status = 400
class Conflict(NAError): status = 409
class Gone(NAError): status = 410
class NotFound(NAError): status = 404

def _canon(obj): return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",",":"))
def _sha(s): return hashlib.sha256(s.encode()).hexdigest()
def _now(): return int(time.time())
def _check_id(v, name):
    if not isinstance(v,str) or not ID_RE.match(v): raise NAError(f"invalid {name}")
    return v
def _check_text(v,name,limit=8000):
    if not isinstance(v,str) or not v.strip() or len(v)>limit: raise NAError(f"invalid {name}")
    return v

class Ledger:
    """追記専用 JSONL。1行=1イベント、prev_hash で連鎖。破損は検出して止まる。"""
    def __init__(self, path):
        self.path = Path(path); self.lock = threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
    def events(self):
        if not self.path.exists(): return []
        out=[]; prev="0"*64
        for i,line in enumerate(self.path.read_text(encoding="utf-8").splitlines(),1):
            if not line.strip(): raise NAError(f"ledger blank line {i}")
            try: ev=json.loads(line)
            except Exception: raise NAError(f"ledger corrupt line {i}")
            body={k:v for k,v in ev.items() if k!="hash"}
            if ev.get("prev_hash")!=prev or ev.get("hash")!=_sha(prev+_canon(body)):
                raise NAError(f"ledger chain broken line {i}")
            if ev.get("seq")!=i: raise NAError(f"ledger seq broken line {i}")
            prev=ev["hash"]; out.append(ev)
        return out
    def append(self, kind, request_id, data):
        with self.lock:
            evs=self.events()
            prev=evs[-1]["hash"] if evs else "0"*64
            ev={"seq":len(evs)+1,"at":_now(),"kind":kind,"request_id":request_id,
                "data":data,"prev_hash":prev}
            ev["hash"]=_sha(prev+_canon(ev))
            with open(self.path,"a",encoding="utf-8") as f:
                f.write(_canon(ev)+"\n"); f.flush(); os.fsync(f.fileno())
            return ev

class Service:
    def __init__(self, ledger_path, outbox_dir=None):
        self.ledger=Ledger(ledger_path)
        self.outbox=Path(outbox_dir) if outbox_dir else Path(ledger_path).parent/"outbox"
        self.outbox.mkdir(parents=True, exist_ok=True)
        self._idem={}  # key -> (fingerprint, result) 台帳から復元
        for ev in self.ledger.events():
            k=ev["data"].get("idempotency_key")
            if k: self._idem[k]=(ev["data"].get("_fp"), ev["data"].get("_result"))

    # ---- 再構成 ----
    def _requests(self):
        reqs={}
        for ev in self.ledger.events():
            d=ev["data"]; rid=ev["request_id"]
            if ev["kind"]=="request_confirmed":
                reqs[rid]={**{k:v for k,v in d.items() if not k.startswith("_")},
                           "request_id":rid,"state":"confirmed","history":[ev["seq"]],
                           "notification":None,"delivery":None,"ack":None,"reply":None,
                           "approval":{"status":"not_requested"},"answers":[]}
                # case_id未記録の既存台帳も、再送せず一意に紐付けられるよう
                # request_idから決定的に導出する (台帳は書き換えない)。
                if not reqs[rid].get("case_id"):
                    reqs[rid]["case_id"]="case-legacy-"+rid.removeprefix("req-")
                    reqs[rid]["case_id_derived"]=True
                else:
                    reqs[rid]["case_id_derived"]=False
            elif rid in reqs:
                r=reqs[rid]; r["history"].append(ev["seq"])
                k=ev["kind"]
                if k=="notification_queued": r["notification"]={"status":"queued",**d}; r["state"]="notified"
                elif k=="notification_sent": r["notification"]={"status":"sent",**d}; r["state"]="notified"
                elif k=="notification_failed": r["notification"]={"status":"failed",**d}
                elif k=="delivered": r["delivery"]=d; r["state"]="delivered"
                elif k=="acknowledged":
                    if d.get("recipient_id")!=r["recipient_id"]: raise NAError("ledger ack recipient mismatch")
                    r["ack"]=d; r["state"]="acknowledged"
                elif k=="replied":
                    if d.get("recipient_id")!=r["recipient_id"]: raise NAError("ledger reply recipient mismatch")
                    r["reply"]=d; r["state"]="replied"
                elif k=="approval_requested": r["approval"]={"status":"pending",**d}; r["state"]="approval_pending"
                elif k=="answer_recorded": r["answers"].append(d)  # 状態は変えない
                elif k in ("approved","rejected"):
                    a=r["approval"]
                    if a.get("status")!="pending" or d.get("identity_verified") is not True or d.get("scope_sha256")!=a.get("scope_sha256") or d.get("approver_id")!=a.get("approver_id"):
                        raise NAError("ledger approval event does not revalidate")
                    r["approval"]={"status":k,**d}; r["state"]=k
                elif k=="expired": r["state"]="expired"
                elif k=="cancelled": r["state"]="cancelled"
        # 期限反映(表示上)。台帳は書き換えない
        now=_now()
        for r in reqs.values():
            if r["state"] not in ("approved","rejected","cancelled") and r.get("expires_at") and now>=r["expires_at"] and (r["state"]!="replied" or r["approval"].get("status")=="pending"):
                r["state"]="expired"
        return reqs
    def get(self, rid):
        r=self._requests().get(rid)
        if not r: raise NotFound("request not found")
        return r
    def list(self): return list(self._requests().values())

    def _idem_check(self,key,fp):
        if key in self._idem:
            old_fp,result=self._idem[key]
            if old_fp!=fp: raise Conflict("idempotency key reused with different content")
            return result
        return None
    def _record(self,kind,rid,data,key=None,fp=None,result=None):
        if key: data={**data,"idempotency_key":key,"_fp":fp,"_result":result}
        ev=self.ledger.append(kind,rid,data)
        if key: self._idem[key]=(fp,result)
        return ev
    def _transition(self,r,to):
        if r["state"]=="expired": raise Gone("request expired")
        if to not in TRANSITIONS[r["state"]]:
            raise Conflict(f"transition {r['state']}->{to} not allowed")

    # ---- 3. A指示欄→宛先付き依頼の確定 ----
    def confirm_request(self, *, recipient_id, title, body, sender_label="human-owner",
                        case_id=None, ttl_seconds=86400, requires_approval=False,
                        idempotency_key=None):
        _check_id(recipient_id,"recipient_id"); _check_text(title,"title",300); _check_text(body,"body")
        if case_id is not None: _check_id(case_id,"case_id")
        if not isinstance(ttl_seconds,int) or isinstance(ttl_seconds,bool) or not (60<=ttl_seconds<=30*86400):
            raise NAError("invalid ttl_seconds")
        fp=_sha(_canon([recipient_id,title,body,case_id,requires_approval]))
        if idempotency_key:
            _check_id(idempotency_key,"idempotency_key")
            hit=self._idem_check(idempotency_key,fp)
            if hit:
                if isinstance(hit,dict) and not hit.get("case_id"):
                    hit={**hit,"case_id":self.get(hit["request_id"]).get("case_id")}
                return hit
        rid="req-"+secrets.token_hex(8)
        # case_id省略時は新規案件として発行する。既存DM案件へ続ける場合は
        # 呼出側が同じcase_idを渡し、(case_id, recipient_id, request_id)で一意化する。
        effective_case_id=case_id or ("case-"+secrets.token_hex(8))
        data={"recipient_id":recipient_id,"title":title,"body":body,
              "body_sha256":_sha(body),"sender_label":sender_label,
              "sender_label_is_declaration":True,"authenticity_proven":False,
              "case_id":effective_case_id,"requires_approval":bool(requires_approval),
              "expires_at":_now()+ttl_seconds}
        result={"request_id":rid,"case_id":effective_case_id,"state":"confirmed",
                "body_sha256":data["body_sha256"],
                "recipient_id":recipient_id,"expires_at":data["expires_at"]}
        self._record("request_confirmed",rid,data,idempotency_key,fp,result)
        return result

    # ---- 通知(adapter受理まで。本人到達ではない) ----
    def notify(self, rid, *, channel="outbox", idempotency_key=None):
        r=self.get(rid)
        fp=_sha(_canon([rid,channel]))
        if idempotency_key:
            hit=self._idem_check(idempotency_key,fp)
            if hit: return hit
        # 再通知: notification_failed 後の notified 状態からのみ再実行可。
        # 通常の notified->notified は TRANSITIONS に無く、重複通知を防ぐ。
        renotify = (r["state"]=="notified"
                    and (r.get("notification") or {}).get("status")=="failed")
        if not renotify:
            self._transition(r,"notified")
        elif r.get("expires_at") and _now()>=r["expires_at"]:
            raise Gone("request expired")
        # 既定adapter: outboxへ1ファイル書くプログラム配送。外部送信はしない。
        msg={"request_id":rid,"case_id":r.get("case_id"),"recipient_id":r["recipient_id"],"title":r["title"],
             "body_sha256":r["body_sha256"],"channel":channel,"queued_at":_now(),
             "claim":"notification_queued_not_delivered"}
        path=self.outbox/f"{rid}.json"
        tmp=path.with_suffix(".tmp")
        tmp.write_text(_canon(msg),encoding="utf-8"); os.replace(tmp,path)
        result={"request_id":rid,"notification":"queued","channel":channel,
                "claim":"queued_only_not_person_delivery"}
        self._record("notification_queued",rid,{"channel":channel,"outbox_file":path.name},
                     idempotency_key,fp,result)
        return result

    def notify_failed(self, rid, *, reason):
        """adapter配送失敗の記録。状態は notified のまま(再通知可能)。

        本人未到達の証明ではなく、adapter が受理・配送できなかった記録。
        再通知は notify() を再実行する(notification status=failed の間だけ許可)。
        """
        r=self.get(rid); _check_text(reason,"reason",1000)
        if r["state"]=="expired": raise Gone("request expired")
        if r["state"]!="notified":
            raise Conflict(f"notify_failed not allowed from {r['state']}")
        data={"reason":reason,
              "claim":"notification_failed_adapter_only_not_person_delivery"}
        self._record("notification_failed",rid,data)
        return {"request_id":rid,"notification":"failed","state":"notified",
                "reason":reason,"renotify_allowed":True,
                "claim":"failed_recorded_state_notified_renotify_allowed"}

    # ---- 4. 担当本人への配送・受領(adapter記録。identity_verifiedで本人性を分ける) ----
    def mark_delivered(self, rid, *, adapter, evidence_ref, identity_verified=False):
        r=self.get(rid); self._transition(r,"delivered")
        _check_text(adapter,"adapter",200); _check_text(evidence_ref,"evidence_ref",500)
        data={"case_id":r.get("case_id"),"adapter":adapter,"evidence_ref":evidence_ref,
              "identity_verified":identity_verified is True,
              "claim":"delivered_to_adapter" if not identity_verified else "delivered_identity_verified"}
        self._record("delivered",rid,data)
        return {"request_id":rid,"state":"delivered","identity_verified":identity_verified is True}
    def acknowledge(self, rid, *, recipient_id, evidence_ref, identity_verified=False,
                    idempotency_key=None, case_id=None):
        r=self.get(rid)
        if case_id is not None and case_id!=r.get("case_id"):
            raise Conflict("ack case_id does not match request case_id")
        if recipient_id!=r["recipient_id"]:
            raise Conflict("ack recipient does not match request recipient")
        fp=_sha(_canon([rid,recipient_id,evidence_ref]))
        if idempotency_key:
            hit=self._idem_check(idempotency_key,fp)
            if hit: return hit
        self._transition(r,"acknowledged")
        data={"case_id":r.get("case_id"),"recipient_id":recipient_id,"evidence_ref":evidence_ref,
              "identity_verified":identity_verified is True,
              "claim":"ack_recorded" if not identity_verified else "ack_identity_verified"}
        result={"request_id":rid,"state":"acknowledged","identity_verified":identity_verified is True}
        self._record("acknowledged",rid,data,idempotency_key,fp,result)
        return result

    # ---- 5. 返信→A表示・原文照合 ----
    def reply(self, rid, *, recipient_id, body, evidence_ref=None, identity_verified=False,
              case_id=None):
        r=self.get(rid)
        if case_id is not None and case_id!=r.get("case_id"):
            raise Conflict("reply case_id does not match request case_id")
        if recipient_id!=r["recipient_id"]:
            raise Conflict("reply recipient does not match request recipient")
        _check_text(body,"body")
        self._transition(r,"replied")
        data={"case_id":r.get("case_id"),"recipient_id":recipient_id,"body":body,"body_sha256":_sha(body),
              "evidence_ref":evidence_ref,"identity_verified":identity_verified is True,
              "in_reply_to_body_sha256":r["body_sha256"]}
        self._record("replied",rid,data)
        return {"request_id":rid,"state":"replied","body_sha256":data["body_sha256"],"identity_verified":identity_verified is True,"claim":"reply_recorded" if identity_verified is not True else "reply_identity_verified"}

    # ---- 承認(回答≠正式承認。正式はidentity_verified必須+対象hash束縛) ----
    def request_approval(self, rid, *, reason, approver_id, options=("approve","reject")):
        r=self.get(rid); self._transition(r,"approval_pending"); _check_text(reason,"reason",1000)
        _check_id(approver_id,"approver_id")
        scope=_sha(_canon([rid,r.get("case_id"),r["recipient_id"],r["title"],r["body_sha256"],r["expires_at"],reason,list(options),approver_id]))
        data={"reason":reason,"options":list(options),"approver_id":approver_id,"scope_sha256":scope}
        self._record("approval_requested",rid,data)
        return {"request_id":rid,"state":"approval_pending","scope_sha256":scope}
    def record_answer(self, rid, *, answer, answered_by_label):
        """自己申告の回答。正式承認にはならない。"""
        r=self.get(rid)
        if r["state"] in ("approved","rejected","cancelled"): raise Conflict("already decided")
        if r["state"]=="expired" or (r.get("expires_at") and _now()>=r["expires_at"]): raise Gone("request expired")
        _check_text(answer,"answer",500); _check_text(answered_by_label,"answered_by_label",200)
        data={"answer":answer,"answered_by_label":answered_by_label,
              "answered_by_self_declared":True,"formal_approval":"not_established"}
        self._record("answer_recorded",rid,data)
        return {"request_id":rid,"answer":"recorded","formal_approval":"not_established"}
    def decide(self, rid, *, decision, approver_id, scope_sha256,
               identity_verified=False, idempotency_key=None):
        if decision not in ("approved","rejected"): raise NAError("invalid decision")
        if identity_verified is not True:
            # 格上げ禁止: 未認証は回答として記録し、正式承認にしない
            return self.record_answer(rid,answer=decision,answered_by_label=approver_id)
        r=self.get(rid)
        fp=_sha(_canon([rid,decision,approver_id,scope_sha256]))
        if idempotency_key:
            hit=self._idem_check(idempotency_key,fp)
            if hit: return hit
        if r["state"]=="expired" or (r.get("expires_at") and _now()>=r["expires_at"]):
            raise Gone("request expired")
        if r["approval"].get("status")!="pending":
            raise Conflict("approval not pending")
        if approver_id!=r["approval"].get("approver_id"):
            raise Conflict("approver is not the designated approver")
        opt="approve" if decision=="approved" else "reject"
        if opt not in r["approval"].get("options",[]):
            raise Conflict("decision not in approval options")
        if scope_sha256!=r["approval"].get("scope_sha256"):
            raise Conflict("scope hash mismatch: approval does not bind to this request")
        self._transition(r,decision)
        data={"approver_id":approver_id,"scope_sha256":scope_sha256,
              "identity_verified":True,"formal_approval":decision}
        result={"request_id":rid,"state":decision,"formal_approval":decision}
        self._record(decision,rid,data,idempotency_key,fp,result)
        return result
    def cancel(self, rid, *, reason):
        r=self.get(rid); self._transition(r,"cancelled"); _check_text(reason,"reason",500)
        self._record("cancelled",rid,{"reason":reason})
        return {"request_id":rid,"state":"cancelled"}
