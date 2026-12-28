"""a_notify_channel 試験。fake transport のみ、実PC・実メールには触れない。"""
import io, json, tempfile, time, unittest
from contextlib import redirect_stdout
from pathlib import Path

import a_notify_channel as anc
import dd_poll


def req(rid="req-1", recipient="self", sha="a" * 64, **kw):
    r = {"request_id": rid, "recipient_id": recipient, "title": "依頼",
         "body": "本文", "body_sha256": sha, "requires_approval": False,
         "expires_at": int(time.time()) + 3600}
    r.update(kw)
    return r


class Fake:
    """(path, payload) を記録し、用意した応答を返す transport。"""
    def __init__(self, pull_resp=None, report_resp=(200, {"ok": True})):
        self.calls = []
        self.pull_resp = pull_resp if pull_resp is not None else (200, {"queued": []})
        self.report_resp = report_resp

    def __call__(self, path, payload):
        self.calls.append((path, payload))
        if path == anc.PULL_PATH:
            if isinstance(self.pull_resp, Exception):
                raise self.pull_resp
            return self.pull_resp
        return self.report_resp


class T(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.state = Path(self.dir) / "a_notify_state.json"

    def test_pull_new_wakes_with_channel_map(self):
        fake = Fake(pull_resp=(200, {"queued": [
            req("req-1", "parent-coordinator"),
            req("req-2", "seat-3", "b" * 64),
            req("req-3", "peer", "c" * 64),
            req("req-4", "self", "d" * 64),
        ]}))
        d = anc.pull_decide(transport=fake, state_path=self.state)
        self.assertEqual(d["decision"], "wake")
        self.assertEqual(d["reason"], "a_request_notify")
        # 経路: 新SD->親AI->サブ。seat宛は親(親AI)pull用にheldで、
        # selfは代替配送のため起きない。wakeはpeer/selfのみ。
        self.assertEqual([r["recipient_id"] for r in d["requests"]],
                         ["peer", "self"])
        self.assertEqual([h["recipient_id"] for h in d["held_for_parent"]],
                         ["parent-coordinator", "seat-3"])
        self.assertTrue(all(h["parent"] == "parent"
                            for h in d["held_for_parent"]))
        cm = d["channel_map"]
        self.assertNotIn("parent-coordinator", cm)
        self.assertEqual(anc.channel_for("seat-3")["kind"],
                         "parent_pull")
        self.assertEqual(cm["peer"]["kind"], "existing_thread_reply")
        self.assertEqual(cm["peer"]["thread"], "existing-thread")
        self.assertEqual(cm["self"]["kind"], "self")
        self.assertEqual(d["requests"][0]["notify_channel"]["kind"],
                         "existing_thread_reply")
        self.assertIn("not_person_delivery", d["claim"])
        self.assertIsNotNone(d["last_reachable_at"])

    def test_dedupe_seen_and_sha_change(self):
        fake = Fake(pull_resp=(200, {"queued": [req()]}))
        self.assertEqual(anc.pull_decide(transport=fake,
                                         state_path=self.state)["decision"],
                         "wake")
        d2 = anc.pull_decide(transport=fake, state_path=self.state)
        self.assertEqual((d2["decision"], d2["reason"]),
                         ("silent", "no_new_requests"))
        # 同じ request_id でも body_sha256 が変われば新規
        fake.pull_resp = (200, {"queued": [req(sha="e" * 64)]})
        self.assertEqual(anc.pull_decide(transport=fake,
                                         state_path=self.state)["decision"],
                         "wake")

    def test_delivered_excluded_and_failed_rewakes(self):
        fake = Fake(pull_resp=(200, {"queued": [req()]}))
        anc.pull_decide(transport=fake, state_path=self.state)
        r = anc.report("delivered", "req-1", evidence_ref="mail-ev-1",
                       transport=fake, state_path=self.state)
        self.assertTrue(r["ok"])
        d = anc.pull_decide(transport=fake, state_path=self.state)
        self.assertEqual(d["decision"], "silent")  # delivered報告済みは除外

        fake2 = Fake(pull_resp=(200, {"queued": [req("req-9", "peer")]}))
        anc.pull_decide(transport=fake2, state_path=self.state)
        anc.report("failed", "req-9", evidence_ref="x", body="x", reason="x",
                   transport=fake2, state_path=self.state)
        d = anc.pull_decide(transport=fake2, state_path=self.state)
        self.assertEqual(d["decision"], "wake")  # 失敗後は再通知できる

    def test_unreachable_silent_and_last_reachable_kept(self):
        ok = Fake(pull_resp=(200, {"queued": []}))
        d = anc.pull_decide(transport=ok, state_path=self.state)
        reachable = d["last_reachable_at"]
        self.assertIsNotNone(reachable)
        for bad in (Fake(pull_resp=ConnectionError("down")),
                    Fake(pull_resp=(404, {"error": "not_live"})),
                    Fake(pull_resp=(None, {"error": "token_missing"}))):
            d = anc.pull_decide(transport=bad, state_path=self.state)
            self.assertEqual((d["decision"], d["reason"]),
                             ("silent", "pull_unreachable"))
            self.assertEqual(d["last_reachable_at"], reachable)
        st = anc.load_state(self.state)
        self.assertEqual(st["last_reachable_at"], reachable)
        self.assertIsNotNone(st["last_unreachable_at"])
        self.assertIsNotNone(st["last_pull_attempt_at"])

    def test_report_payloads(self):
        fake = Fake()
        anc.report("delivered", "req-1", evidence_ref="ev1",
                   transport=fake, state_path=self.state)
        anc.report("ack", "req-1", evidence_ref="ev2",
                   recipient_id="seat-1", body="受領",
                   transport=fake, state_path=self.state)
        anc.report("reply", "req-1", evidence_ref="ev3",
                   recipient_id="seat-1", body="完了",
                   transport=fake, state_path=self.state)
        self.assertEqual([p for p, _ in fake.calls],
                         [anc.REPORT_PATH] * 3)
        p0, p1, p2 = [payload for _, payload in fake.calls]
        self.assertEqual(p0, {"request_id": "req-1", "event": "delivered",
                              "adapter": anc.ADAPTER, "evidence_ref": "ev1",
                              "recipient_id": None, "body": None,
                              "reason": None})
        self.assertEqual((p1["event"], p1["recipient_id"], p1["body"]),
                         ("ack", "seat-1", "受領"))
        self.assertEqual((p2["event"], p2["body"]), ("reply", "完了"))

    def test_report_failure_does_not_update_state(self):
        fake = Fake(pull_resp=(200, {"queued": [req()]}),
                    report_resp=(503, {"ok": False}))
        anc.pull_decide(transport=fake, state_path=self.state)
        r = anc.report("failed", "req-1", reason="x", transport=fake,
                       state_path=self.state)
        self.assertFalse(r["ok"])
        # 報告が届いていないので既知は消えず、連発wakeしない
        self.assertEqual(anc.pull_decide(transport=fake,
                                         state_path=self.state)["decision"],
                         "silent")

    def test_decide_pure_and_filters(self):
        state = anc.empty_state()
        d = anc.decide([req(), req("req-2", "unknown-x", "f" * 64),
                        req("req-3", "self", "0" * 64,
                            expires_at=int(time.time()) - 10),
                        {"request_id": "broken"}], state)
        self.assertEqual(d["decision"], "wake")
        self.assertEqual([r["request_id"] for r in d["requests"]],
                         ["req-1"])  # 期限切れ・壊れた要素は除外
        # 不明宛先も代替配送せずheld (親不明)
        self.assertEqual([h["request_id"] for h in d["held_for_parent"]],
                         ["req-2"])
        self.assertIsNone(d["held_for_parent"][0]["parent"])
        self.assertEqual(state["known"], {})  # 入力stateは不変

    def test_cli_pull_and_reports(self):
        fake = Fake(pull_resp=(200, {"queued": [req()]}))
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = anc.main(["pull"], transport=fake, state_path=self.state)
        self.assertEqual(code, 0)
        out = json.loads(buf.getvalue())
        self.assertEqual((out["decision"], out["reason"]),
                         ("wake", "a_request_notify"))
        self.assertEqual(len(buf.getvalue().strip().splitlines()), 1)

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = anc.main(["report-reply", "req-1", "seat-1", "ev9"],
                            transport=fake, state_path=self.state,
                            stdin_text="返信本文\n")
        self.assertEqual(code, 0)
        payload = fake.calls[-1][1]
        self.assertEqual((payload["event"], payload["body"],
                          payload["evidence_ref"]),
                         ("reply", "返信本文", "ev9"))

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = anc.main(["report-failed", "req-1", "mail", "down"],
                            transport=fake, state_path=self.state)
        self.assertEqual(code, 0)
        payload = fake.calls[-1][1]
        self.assertEqual(payload["reason"], "mail down")

        with redirect_stdout(io.StringIO()):
            self.assertEqual(anc.main(["report-reply", "req-1", "x", "e"],
                                      transport=fake,
                                      state_path=self.state,
                                      stdin_text="  "), 2)
            self.assertEqual(anc.main(["bogus"], transport=fake,
                                      state_path=self.state), 2)


    def test_parent_only_held_not_seen_not_wake(self):
        fake = Fake(pull_resp=(200, {"queued": [
            req("req-1", "parent-coordinator"),
            req("req-2", "seat-4", "b" * 64)]}))
        for _ in range(2):  # 何度pullしてもheld、seenで消えない
            d = anc.pull_decide(transport=fake, state_path=self.state)
            self.assertEqual((d["decision"], d["reason"]),
                             ("silent", "held_for_parent"))
            self.assertEqual(len(d["held_for_parent"]), 2)
        st = anc.load_state(self.state)
        self.assertEqual(st["known"], {})  # seenを付けない


class DdPollIntegration(unittest.TestCase):
    def silent(self):
        return {"decision": "silent", "reason": "quiet", "disable": False,
                "payload": {}, "wake_key": None}

    def test_silent_becomes_a_request_wake(self):
        def pull_fn():
            return {"decision": "wake", "reason": "a_request_notify",
                    "requests": [req()], "channel_map": {"seat-1": {}},
                    "claim": anc.CLAIM}
        d = dd_poll.maybe_a_notify(self.silent(), pull_fn=pull_fn)
        self.assertEqual((d["decision"], d["reason"]),
                         ("wake", "a_request_notify"))
        self.assertEqual(d["payload"]["requests"][0]["request_id"], "req-1")
        self.assertIn("a_request:req-1", d["wake_key"])

    def test_existing_wake_has_priority(self):
        called = []
        wake = {"decision": "wake", "reason": "fetch_failure:X",
                "disable": False, "payload": {}, "wake_key": "fail:X"}
        d = dd_poll.maybe_a_notify(
            wake, pull_fn=lambda: called.append(1))
        self.assertEqual(d["reason"], "fetch_failure:X")
        self.assertEqual(called, [])  # 既存wake時は呼ばない

    def test_pull_error_keeps_silent_with_note(self):
        def boom():
            raise ImportError("no module")
        d = dd_poll.maybe_a_notify(self.silent(), pull_fn=boom)
        self.assertEqual(d["decision"], "silent")
        self.assertIn("a_notify_error", d["payload"])

    def test_pull_silent_annotates_reason(self):
        d = dd_poll.maybe_a_notify(
            self.silent(),
            pull_fn=lambda: {"decision": "silent",
                             "reason": "pull_unreachable", "requests": []})
        self.assertEqual(d["decision"], "silent")
        self.assertEqual(d["payload"]["a_notify"], "pull_unreachable")


if __name__ == "__main__":
    unittest.main()
