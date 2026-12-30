"""Offline regression tests. No credentials or network required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import controller as c


class Wake(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.q = Path(tmp.name) / "queue.json"
        self.s = self.q.with_name("state.json")
        self.args = ["--queue", str(self.q), "--state", str(self.s), "--member-id", "test"]
        self.items = [dict(id=str(i), status="pending", kind="new") for i in range(4)]
        for name, val in [("load_key", "fake"), ("send_dm", {"structuredContent":
                           {"ok": True, "message_id": "m1"}})]:
            p = patch.object(c, name, return_value=val)
            setattr(self, name, p.start())
            self.addCleanup(p.stop)
        output = patch("builtins.print")
        output.start()
        self.addCleanup(output.stop)

    def go(self, items, *extra):
        self.q.write_text(json.dumps({"items": items}), encoding="utf-8")
        return c.main(self.args + list(extra))

    def test_preview(self):
        self.assertEqual(self.go(self.items[:1], "--dry-run"), 0)
        self.assertFalse(self.s.exists())
        self.load_key.assert_not_called()
        self.send_dm.assert_not_called()
        self.assertEqual(self.go(self.items[:1]), 0)
        self.send_dm.assert_called_once()
        before = self.s.read_bytes()
        self.go(self.items, "--dry-run")
        self.assertEqual(self.s.read_bytes(), before)

    def test_limit(self):
        self.go(self.items)
        self.assertEqual(len(json.loads(self.s.read_bytes())["seen"]), 3)
        self.go(self.items)
        self.assertEqual(self.send_dm.call_count, 4)
        self.assertTrue(self.send_dm.call_args.args[2].endswith(": 3"))
        self.go(self.items)
        self.assertEqual(self.send_dm.call_count, 4)

    def test_partial(self):
        self.send_dm.side_effect = [{"message_id": "m1"}, TimeoutError()]
        self.assertEqual(self.go(self.items), 2)
        state = json.loads(self.s.read_bytes())
        self.assertEqual(list(state["seen"]), [c.fingerprint(self.items[0])])
        self.assertEqual(list(state["pending"]), [c.fingerprint(self.items[1])])
        self.assertEqual(self.go(self.items[:2]), 2)
        self.assertEqual(self.send_dm.call_count, 2)
        self.send_dm.side_effect = [{"message_id": "m3"}, {"message_id": "m4"}]
        self.assertEqual(self.go(self.items), 2)
        self.assertEqual(self.send_dm.call_count, 4)

    def test_invalid_receipt(self):
        self.send_dm.return_value = {"ok": False, "message_id": "bad"}
        self.assertEqual(self.go(self.items), 2)
        self.assertNotIn("seen", json.loads(self.s.read_bytes()))
        with self.assertRaises(ValueError):
            c.receipt({"ok": True})

    def test_lock(self):
        Path(str(self.s) + ".lock").mkdir()
        self.assertEqual(self.go(self.items), 2)
        self.send_dm.assert_not_called()

    def test_duplicate_and_expiry(self):
        i = self.items[0]
        self.assertEqual(c.decide([i, i], {}, 1)[0], [i])
        state = {"seen": {c.fingerprint(i): 1}}
        self.assertEqual(c.decide([i], state, 900)[0], [])
        self.assertEqual(c.decide([i], state, 901)[0], [i])
        self.assertEqual(c.decide([dict(i, revision="2")], state, 2)[0], [dict(i, revision="2")])

    def test_filters(self):
        i = self.items[0]
        self.go([dict(i, status="done"), dict(i, status="processing"),
                 dict(i, kind="other"), dict(i, expires_at=1)])
        self.send_dm.assert_not_called()

    def test_frames(self):
        for frame in [{"id": 2, "error": {}}, {"id": 2, "result": {"isError": True}},
                      {"id": 1, "result": {}}]:
            with self.assertRaises(ValueError):
                c.parse_response(json.dumps(frame), 2)
        frame = {"id": 2, "result": {"content": [{"text": '{"message_id":"abc"}'}]}}
        text = 'data: {"method":"progress"}\n\ndata: ' + json.dumps(frame)
        self.assertEqual(c.receipt(c.parse_response(text, 2)), "abc")


class Contract(unittest.TestCase):
    def test_recipient_list(self):
        with patch.object(c, "mcp_call", side_effect=[
                {}, {"structuredContent": {"message_id": "m1"}}]) as rpc:
            result = c.send_dm("mock", "one", "demo", "key")
        args = rpc.call_args.args[2]["arguments"]["request"]
        self.assertEqual(args["member_ids"], ["one"])
        self.assertNotIn("member_id", args)
        self.assertEqual(c.receipt(result), "m1")


if __name__ == "__main__":
    unittest.main()
