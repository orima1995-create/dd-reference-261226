import tempfile, unittest
from pathlib import Path
import a_request_api as A


class TestApi(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        (self.root / "a_interface_token.txt").write_text("tok-123")
        self.api = A.Api(self.root)

    def test_roundtrip_and_claims(self):
        self.assertTrue(self.api.token_ok("tok-123"))
        self.assertFalse(self.api.token_ok("nope"))
        r = self.api.create({"recipient_id": "peer", "title": "t",
                             "body": "b", "idempotency_key": "k1"})
        self.assertEqual(r["notification"], "queued")
        self.assertIn("not_delivered", r["claim"])
        r2 = self.api.create({"recipient_id": "peer", "title": "t",
                              "body": "b", "idempotency_key": "k1"})
        self.assertEqual(r2["request_id"], r["request_id"])
        self.assertEqual(len(self.api.pull()["queued"]), 1)
        self.api.report({"request_id": r["request_id"],
                         "event": "delivered", "evidence_ref": "mail:1"})
        self.assertEqual(self.api.pull()["queued"], [])
        with self.assertRaises(Exception):
            self.api.report({"request_id": r["request_id"], "event": "ack",
                             "recipient_id": "self",
                             "evidence_ref": "ack:x"})
        self.api.report({"request_id": r["request_id"], "event": "ack",
                         "recipient_id": "peer", "evidence_ref": "ack:1"})
        self.api.report({"request_id": r["request_id"], "event": "reply",
                         "recipient_id": "peer", "body": "返信",
                         "evidence_ref": "mail:2"})
        ap = self.api.approval_request({"request_id": r["request_id"],
                                        "reason": "確認"})
        out = self.api.decide({"request_id": r["request_id"],
                               "decision": "approved",
                               "scope_sha256": ap["scope_sha256"]})
        self.assertEqual(out["formal_approval"], "approved")
        lst = self.api.list_requests()["requests"][0]
        self.assertEqual(lst["state"], "approved")
        self.assertFalse(lst["ack"]["identity_verified"])


    def test_case_id_pull_list_and_dm_link(self):
        # 既存DM案件を指定: pull/list/create/report全て同じcase_id+link_key
        r = self.api.create({"recipient_id": "seat-4", "title": "t",
                              "body": "b", "case_id": "case-dm-001"})
        self.assertEqual(r["case_id"], "case-dm-001")
        self.assertEqual(r["link_key"],
                         f"case-dm-001:seat-4:{r['request_id']}")
        q = self.api.pull()["queued"][0]
        self.assertEqual(q["case_id"], "case-dm-001")
        self.assertEqual(q["link_key"], r["link_key"])
        lst = self.api.list_requests()["requests"][0]
        self.assertEqual((lst["case_id"], lst["link_key"]),
                         ("case-dm-001", r["link_key"]))
        # 同じ案件・別担当はlink_keyが分かれる (DM取り違え防止)
        r2 = self.api.create({"recipient_id": "seat-1", "title": "t",
                               "body": "b", "case_id": "case-dm-001"})
        self.assertNotEqual(r2["link_key"], r["link_key"])
        # case_id省略時は新規発行され、pull/listで欠けない
        r3 = self.api.create({"recipient_id": "seat-4", "title": "t",
                               "body": "b2"})
        self.assertTrue(r3["case_id"].startswith("case-"))
        self.assertTrue(all(x.get("case_id") and x.get("link_key")
                            for x in self.api.pull()["queued"]))
        # 案件取り違えのreportは止める
        with self.assertRaises(Exception):
            self.api.report({"request_id": r["request_id"],
                              "case_id": "case-other", "event": "delivered",
                              "evidence_ref": "dm:1"})
        out = self.api.report({"request_id": r["request_id"],
                                "case_id": "case-dm-001",
                                "event": "delivered",
                                "evidence_ref": "dm:1"})
        self.assertEqual(out["link_key"], r["link_key"])
        # 不正case_idは確定しない
        with self.assertRaises(Exception):
            self.api.create({"recipient_id": "seat-4", "title": "t",
                              "body": "b", "case_id": "bad id!"})

    def test_legacy_case_id_derived_without_resend(self):
        # case_id未記録の既存台帳: 書き換え・再送なしで決定的に導出
        import notify_approval as na
        svc = self.api.svc()
        rid = "req-legacy0001"
        svc.ledger.append("request_confirmed", rid, {
            "recipient_id": "seat-4", "title": "old", "body": "old",
            "body_sha256": na._sha("old"), "sender_label": "human",
            "case_id": None, "requires_approval": False,
            "expires_at": na._now() + 86400})
        svc.ledger.append("notification_queued", rid,
                          {"channel": "x", "outbox_file": "x.json"})
        q = [x for x in self.api.pull()["queued"]
             if x["request_id"] == rid][0]
        self.assertEqual(q["case_id"], "case-legacy-legacy0001")
        self.assertTrue(q["case_id_derived"])
        self.assertEqual(q["link_key"],
                         "case-legacy-legacy0001:seat-4:req-legacy0001")
        lst = [x for x in self.api.list_requests()["requests"]
               if x["request_id"] == rid][0]
        self.assertEqual(lst["case_id"], q["case_id"])


    def test_parent_token_scoped_to_own_seats(self):
        (self.root / "a_parent_token.txt").write_text("parent-tok")
        self.assertEqual(self.api.token_role("parent-tok"), "parent")
        self.assertEqual(self.api.token_role("tok-123"), "program")
        self.assertIsNone(self.api.token_role("nope"))
        mine = self.api.create({"recipient_id": "seat-4", "title": "t",
                                 "body": "b", "case_id": "case-dm-9"})
        other_req = self.api.create({"recipient_id": "peer", "title": "t",
                          "body": "b", "case_id": "case-dm-9"})
        q = self.api.pull(role="parent")["queued"]
        self.assertEqual([x["request_id"] for x in q], [mine["request_id"]])
        self.assertEqual(q[0]["case_id"], "case-dm-9")
        with self.assertRaises(Exception):
            self.api.report({"request_id": other_req["request_id"], "event": "delivered",
                              "evidence_ref": "dm:x"}, role="parent")

    def test_allowlist(self):
        with self.assertRaises(Exception):
            self.api.create({"recipient_id": "evil", "title": "t",
                             "body": "b"})


if __name__ == "__main__":
    unittest.main()
