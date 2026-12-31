import contextlib
import io
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import controller
import first_once


class First(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.q = Path(folder.name)/"queue"
        self.s = Path(folder.name)/"state"
        self.s.write_text('{"recipient":"one"}')
        self.row = dict(id="case", revision="1", title="demo", member_id="one",
                        kind="new", status="pending", expires_at=int(time.time())+300)
        self.put(self.row)
        self.args = ["--queue",str(self.q),"--state",str(self.s),"--id","case",
                     "--revision","1","--member-id","one"]
        for name, result in [("load_key","mock"),("send_dm",{"message_id":"mock-id"})]:
            obj = patch.object(controller,name,return_value=result)
            setattr(self,name,obj.start())
            self.addCleanup(obj.stop)
        self.initial = self.s.read_bytes()
        self.assertEqual(self.invoke("--dry-run"),0)
        self.approve = ["--approved-once",self.output.split()[-1]]

    def put(self,*items):
        self.q.write_text(json.dumps(dict(items=items)))

    def invoke(self,*args):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
            result = first_once.main(self.args+list(args))
        self.output = out.getvalue()
        return result

    def untouched(self):
        self.load_key.assert_not_called()
        self.send_dm.assert_not_called()
        self.assertEqual(self.s.read_bytes(),self.initial)

    def test_dry_and_no_approval(self):
        self.untouched()
        with self.assertRaises(SystemExit):
            self.invoke()
        self.assertEqual(self.invoke("--approved-once","no"),2)
        self.untouched()

    def test_changed_or_unknown(self):
        for name,value in [("id","other"),("revision","2"),("revision",True),
                           ("member_id","other"),("title","changed"),("status","unknown"),
                           ("expires_at",0),("expires_at",None),("kind","unknown")]:
            self.put(self.row | {name:value})
            self.assertEqual(self.invoke(*self.approve),2,name)
        for field in self.row:
            self.put({k:v for k,v in self.row.items() if k!=field})
            self.assertEqual(self.invoke(*self.approve),2)
        self.untouched()

    def test_extra_even_if_inactive(self):
        for extra in [self.row,self.row | {"status":"done"}]:
            self.put(self.row,extra)
            self.assertEqual(self.invoke(*self.approve),2)
        self.q.write_text('{"items":[],"items":['+json.dumps(self.row)+']}')
        self.assertEqual(self.invoke(*self.approve),2)
        self.untouched()

    def test_state(self):
        for state in [{},{"recipient":"other"},{"recipient":"one","pending":{}}]:
            self.s.write_text(json.dumps(state))
            self.assertEqual(self.invoke(*self.approve),2)
        self.s.unlink()
        self.assertEqual(self.invoke(*self.approve),2)
        self.load_key.assert_not_called()

    def test_snapshot_and_replay(self):
        original = controller.run
        def swap(args,path):
            self.put(self.row | {"title":"other"},self.row)
            return original(args,path)
        with patch.object(controller,"run",side_effect=swap):
            self.assertEqual(self.invoke(*self.approve),0)
        self.put(self.row)
        self.assertEqual(self.invoke(*self.approve),2)
        self.send_dm.assert_called_once()
        self.assertEqual(self.send_dm.call_args.args[1:3],("one","[Your Controller] new: demo"))

    def test_uncertain(self):
        self.send_dm.side_effect = TimeoutError()
        self.assertEqual(self.invoke(*self.approve),2)
        self.assertEqual(self.invoke(*self.approve),2)
        self.send_dm.assert_called_once()
        self.assertTrue(json.loads(self.s.read_bytes())["pending"])

    def test_active_lock_and_approval_context(self):
        lock = Path(str(self.s)+".lock")
        lock.mkdir()
        self.assertEqual(self.invoke(*self.approve),2)
        self.assertTrue(lock.is_dir())
        lock.rmdir()
        for field,val in [("--member-id","other"),("--id","other"),("--revision","2")]:
            i = self.args.index(field)+1
            before = self.args[i]
            self.args[i] = val
            self.assertEqual(self.invoke(*self.approve),2)
            self.args[i] = before
        self.untouched()
