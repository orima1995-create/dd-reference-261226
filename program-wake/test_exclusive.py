"""Finite mocked sender acceptance: concurrent callers and interruption after effect."""
import json, tempfile, threading, unittest, urllib.request
from pathlib import Path
from unittest.mock import patch
import controller as c
class Exclusive(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.q=Path(d.name)/"queue.json"; self.s=Path(d.name)/"state.json"
        self.q.write_text(json.dumps({"items":[{"id":"finite","revision":"1","kind":"new","status":"pending"}]}))
        self.args=["--queue",str(self.q),"--state",str(self.s),"--member-id","synthetic"]
        self.addCleanup(patch.stopall)
        patch.object(urllib.request,"urlopen",side_effect=AssertionError("network disabled")).start()
        patch.object(c,"load_key",return_value="fake").start()
    def test_concurrent_real_lock(self):
        entered=threading.Event(); release=threading.Event(); result=[]
        def sender(*a):
            entered.set()
            if not release.wait(3): raise TimeoutError("fixture timeout")
            return {"ok":True,"message_id":"mock-1"}
        with patch.object(c,"send_dm",side_effect=sender) as send:
            t=threading.Thread(target=lambda: result.append(c.main(self.args)))
            t.start()
            try:
                self.assertTrue(entered.wait(2))
                self.assertEqual(c.main(self.args),2)
                self.assertEqual(send.call_count,1)
            finally:
                release.set();t.join(4)
            self.assertEqual(result,[0]);self.assertEqual(send.call_count,1)
            self.assertEqual(len(json.loads(self.s.read_text())["receipts"]),1)
    def test_after_effect_before_commit(self):
        real_save=c.save
        calls=0
        def stop_after_effect(path,state):
            nonlocal calls
            calls+=1
            if calls==2: raise OSError("mock loss before receipt durable")
            return real_save(path,state)
        with patch.object(c,"send_dm",return_value={"ok":True,"message_id":"mock-2"}) as send:
            with patch.object(c,"save",side_effect=stop_after_effect):
                with self.assertRaises(OSError): c.main(self.args)
            before=json.loads(self.s.read_text())
            self.assertEqual(len(before["pending"]),1)
            self.assertNotIn("receipts",before)
            self.assertEqual(c.main(self.args),2)
            self.assertEqual(send.call_count,1)
            self.assertEqual(json.loads(self.s.read_text()),before)
if __name__=="__main__": unittest.main()
