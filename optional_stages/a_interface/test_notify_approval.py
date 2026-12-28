import json, tempfile, unittest
from pathlib import Path
from notify_approval import Service, Conflict, Gone, NAError

class T(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.mkdtemp(); self.s=Service(Path(self.dir)/"ledger.jsonl")
    def mk(self,**kw):
        return self.s.confirm_request(recipient_id="seat-d1",title="依頼",body="本文",**kw)["request_id"]
    def test_full_roundtrip(self):
        rid=self.mk()
        self.assertEqual(self.s.notify(rid)["notification"],"queued")
        self.assertTrue((Path(self.dir)/"outbox"/f"{rid}.json").exists())
        self.s.mark_delivered(rid,adapter="parent-ledger",evidence_ref="ev1")
        self.s.acknowledge(rid,recipient_id="seat-d1",evidence_ref="ack1")
        r=self.s.reply(rid,recipient_id="seat-d1",body="完了")
        self.assertEqual(self.s.get(rid)["state"],"replied")
        self.assertEqual(self.s.get(rid)["reply"]["body_sha256"],r["body_sha256"])
    def test_wrong_recipient_ack_reply_rejected(self):
        rid=self.mk(); self.s.notify(rid)
        with self.assertRaises(Conflict): self.s.acknowledge(rid,recipient_id="seat-x",evidence_ref="a")
        with self.assertRaises(Conflict): self.s.reply(rid,recipient_id="seat-x",body="x")
    def test_answer_is_not_formal_approval(self):
        rid=self.mk(); a=self.s.request_approval(rid,reason="可否",approver_id="owner")
        out=self.s.decide(rid,decision="approved",approver_id="owner",
                          scope_sha256=a["scope_sha256"],identity_verified=False)
        self.assertEqual(out["formal_approval"],"not_established")
        self.assertEqual(self.s.get(rid)["state"],"approval_pending")
    def test_formal_approval_binds_scope(self):
        rid=self.mk(); a=self.s.request_approval(rid,reason="可否",approver_id="owner")
        with self.assertRaises(Conflict):
            self.s.decide(rid,decision="approved",approver_id="owner",
                          scope_sha256="0"*64,identity_verified=True)
        out=self.s.decide(rid,decision="approved",approver_id="owner",
                          scope_sha256=a["scope_sha256"],identity_verified=True,
                          idempotency_key="k1")
        self.assertEqual(out["state"],"approved")
        again=self.s.decide(rid,decision="approved",approver_id="owner",
                            scope_sha256=a["scope_sha256"],identity_verified=True,
                            idempotency_key="k1")
        self.assertEqual(again,out)  # 冪等
    def test_idempotency_conflict(self):
        self.mk(idempotency_key="dup")
        with self.assertRaises(Conflict):
            self.s.confirm_request(recipient_id="seat-d1",title="別",body="別",idempotency_key="dup")
    def test_ledger_tamper_detected(self):
        rid=self.mk(); p=Path(self.dir)/"ledger.jsonl"
        lines=p.read_text().splitlines(); ev=json.loads(lines[0]); ev["data"]["body"]="改竄"
        p.write_text(json.dumps(ev,ensure_ascii=False)+"\n")
        with self.assertRaises(NAError): Service(p).list()
    def test_expired_and_cancel(self):
        rid=self.mk(ttl_seconds=60)
        # 期限を過去に見せるため台帳のexpires_atは変えず、遷移規則だけ確認
        self.s.cancel(rid,reason="中止")
        with self.assertRaises(Conflict): self.s.notify(rid)
    def test_reload_restores_state_and_idem(self):
        rid=self.mk(idempotency_key="r1"); self.s.notify(rid)
        s2=Service(Path(self.dir)/"ledger.jsonl")
        self.assertEqual(s2.get(rid)["state"],"notified")
        self.assertEqual(s2.confirm_request(recipient_id="seat-d1",title="依頼",body="本文",
                                            idempotency_key="r1")["request_id"],rid)
    def test_strict_identity_and_designated_approver(self):
        rid=self.mk(); a=self.s.request_approval(rid,reason="可否",approver_id="owner")
        out=self.s.decide(rid,decision="approved",approver_id="owner",
                          scope_sha256=a["scope_sha256"],identity_verified="false")
        self.assertEqual(out["formal_approval"],"not_established")
        with self.assertRaises(Conflict):
            self.s.decide(rid,decision="approved",approver_id="other",
                          scope_sha256=a["scope_sha256"],identity_verified=True)
    def test_no_shortcut_ack(self):
        rid=self.mk()
        with self.assertRaises(Conflict): self.s.acknowledge(rid,recipient_id="seat-d1",evidence_ref="a")
    def test_invalid_inputs(self):
        with self.assertRaises(NAError): self.s.confirm_request(recipient_id="bad id!",title="t",body="b")
        with self.assertRaises(NAError): self.s.confirm_request(recipient_id="seat-d1",title=" ",body="b")
        with self.assertRaises(NAError): self.mk(ttl_seconds=1)
    def test_notify_failed_keeps_notified_and_renotify(self):
        rid=self.mk(); self.s.notify(rid)
        out=self.s.notify_failed(rid,reason="mail adapter down")
        self.assertEqual(out["notification"],"failed")
        self.assertEqual(out["state"],"notified")
        got=self.s.get(rid)
        self.assertEqual(got["state"],"notified")
        self.assertEqual(got["notification"]["status"],"failed")
        self.assertEqual(got["notification"]["reason"],"mail adapter down")
        # 再通知可能で、以後は通常遷移に戻る
        self.assertEqual(self.s.notify(rid)["notification"],"queued")
        self.assertEqual(self.s.get(rid)["notification"]["status"],"queued")
        self.s.mark_delivered(rid,adapter="parent-ledger",evidence_ref="ev1")
        self.assertEqual(self.s.get(rid)["state"],"delivered")
    def test_notify_failed_guards(self):
        rid=self.mk()
        with self.assertRaises(Conflict): self.s.notify_failed(rid,reason="x")  # 未通知
        self.s.notify(rid)
        with self.assertRaises(NAError): self.s.notify_failed(rid,reason=" ")
        # 失敗記録なしの notified->notified 重複通知は不可
        with self.assertRaises(Conflict): self.s.notify(rid)
        self.s.mark_delivered(rid,adapter="a",evidence_ref="e")
        with self.assertRaises(Conflict): self.s.notify_failed(rid,reason="late")
if __name__=="__main__": unittest.main()
