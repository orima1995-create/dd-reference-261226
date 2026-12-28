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

    def test_allowlist(self):
        with self.assertRaises(Exception):
            self.api.create({"recipient_id": "evil", "title": "t",
                             "body": "b"})


if __name__ == "__main__":
    unittest.main()
