"""Canonical reply retrieval regression; fixture-only, no live agent/auth data."""
import unittest, tempfile, pathlib, secrets, sqlite3, hashlib, json
from contextlib import closing
from host_cli import LocalPort, run
from direct_core import Refused

class CanonicalReplyRead(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(prefix='fixture-b-host-')
        self.addCleanup(self.t.cleanup)
        self.db=pathlib.Path(self.t.name)/'b-host.sqlite3'
        self.owner,self.worker,self.app=(secrets.token_hex(24) for _ in range(3))
        self.s={'project':'project-a','seat':'seat-1','generation':1,'epoch':0}
        self.call('init',owner=self.owner,worker=self.worker,approval_app=self.app)
    def call(self,op,**kw):
        return run(self.db,{'op':op,'scope':self.s,'cap':self.owner,**kw})
    def sent(self,rid='request-one'):
        self.assertEqual(self.call('send',id=rid,body='Original question')['delivery'],'SAVED')
    def answered(self,rid='request-one',body='Canonical reply'):
        self.sent(rid)
        self.call('claim',cap=self.worker,id=rid,hint={'request_id':rid})
        self.call('reply',cap=self.worker,id=rid,reply_id='reply-'+rid,attempt=1,body=body)
    def read(self,rid='request-one',**kw):
        return self.call('reply_read',id=rid,role='owner',**kw)
    def page(self,cursor=0,**kw):
        return self.call('reply_page',cursor=cursor,role='owner',**kw)
    def digest(self):
        return hashlib.sha256(self.db.read_bytes()).hexdigest()
    def test_owner_original_and_exact_correlation(self):
        self.answered()
        got=self.read()
        self.assertEqual(got['body'],'Canonical reply')
        self.assertEqual((got['state'],got['request_id'],got['reply_id'],got['attempt'],got['scope']),
                         ('REPLIED','request-one','reply-request-one',1,self.s))
        self.assertEqual(got['digest'],hashlib.sha256(got['body'].encode()).hexdigest())
        self.assertIsInstance(got['cursor'],int); self.assertTrue(got['event_id'])
    def test_current_worker_own_and_wrong_roles(self):
        self.answered()
        self.assertEqual(self.call('reply_read',id='request-one',role='worker',cap=self.worker),self.read())
        for role,cap in [('owner',self.worker),('worker',self.owner),('owner',self.app),('worker',self.app),('arbitrary',self.owner)]:
            with self.subTest(role=role),self.assertRaises(Refused):
                self.call('reply_read',id='request-one',role=role,cap=cap)
    def test_read_is_idempotent_physically_readonly(self):
        self.answered()
        before=self.digest()
        one=self.read(); two=self.read(); p=self.page()
        self.assertEqual(one,two);self.assertEqual(p['items'],[one]);self.assertEqual(p['next_cursor'],one['cursor'])
        self.assertEqual(before,self.digest())
    def test_scope_and_generation_mismatch_denied(self):
        self.answered()
        for wrong in [{'project':'project-b'},{'seat':'seat-2'},{'generation':2},{'epoch':1}]:
            with self.subTest(wrong=wrong):
                with self.assertRaises(Refused):self.read(scope=self.s|wrong)
                with self.assertRaises(Refused):self.read(result_scope=self.s|wrong)
        with self.assertRaises(Refused):self.read('missing-request')
    def test_pending_and_active_never_return_body(self):
        self.sent()
        with self.assertRaises(Refused):self.read()
        self.assertEqual(self.page()['items'],[])
        self.call('claim',cap=self.worker,id='request-one',hint={'request_id':'request-one'})
        with self.assertRaises(Refused):self.read()
        self.assertEqual(self.page()['items'],[])
    def test_owner_after_stop_and_restart_old_worker_denied(self):
        self.answered()
        expected=self.read()
        self.call('stop')
        current=self.s|{'epoch':1}
        for role,cap in [('worker',self.worker),('owner',self.owner)]:
            with self.assertRaises(Refused):self.call('reply_read',id='request-one',role=role,cap=cap)
        before=self.digest()
        self.assertEqual(self.read(scope=current,result_scope=self.s),expected)
        self.assertEqual(self.page(scope=current,result_scope=self.s)['items'],[expected])
        self.assertEqual(before,self.digest())
        with self.assertRaises(Refused):
            self.call('reply_read',scope=current,result_scope=self.s,id='request-one',role='worker',cap=self.worker)
        LocalPort(self.db).close_host(self.owner)
        self.assertEqual(self.read(scope=current,result_scope=self.s),expected)
        self.call('reconcile_restart')
        self.assertEqual(self.read(scope=current,result_scope=self.s),expected)
        self.call('resume',scope=current)
        self.assertEqual(self.read(scope=self.s|{'epoch':2},result_scope=self.s),expected)
    def test_cursor_page_repeat_and_invalid(self):
        self.answered('request-one','one')
        self.answered('request-two','two')
        page1=self.page(limit=1)
        self.assertEqual([x['body'] for x in page1['items']],['one'])
        page2=self.page(page1['next_cursor'],limit=1)
        self.assertEqual([x['body'] for x in page2['items']],['two'])
        self.assertEqual(self.page(page1['next_cursor'],limit=1),page2)
        self.assertEqual(self.page(page2['next_cursor'])['items'],[])
        for bad in [-1,True,'0']:
            with self.assertRaises(Refused):self.page(bad)
    def edit_record(self,fn):
        # Fault injection only: simulated corruption of fixture storage.
        with closing(sqlite3.connect(self.db)) as c,c:
            rec=json.loads(c.execute('select record from records where id=?',('request-one',)).fetchone()[0])
            fn(rec)
            c.execute('update records set record=? where id=?',(json.dumps(rec),'request-one'))
    def test_corrupt_body_digest_denied(self):
        self.answered()
        self.edit_record(lambda r:r['reply'].update(body='altered'))
        with self.assertRaises(Refused):self.read()
        with self.assertRaises(Refused):self.page()
    def test_missing_delivery_receipt_denied(self):
        self.answered()
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('delete from receipts where id=?',('request-one',))
        with self.assertRaises(Refused):self.read()
    def test_missing_committed_event_denied(self):
        self.answered()
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("delete from events where request_id=? and kind='REPLY_COMMITTED'",('request-one',))
        with self.assertRaises(Refused):self.read()
    def test_old_generation_even_owner_denied(self):
        self.answered()
        # Test-only generation rotation; production rotation remains outside this candidate.
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('update authority set generation=2, worker_hash=?',(hashlib.sha256(secrets.token_hex(24).encode()).hexdigest(),))
        with self.assertRaises(Refused):self.read()
        with self.assertRaises(Refused):self.read(scope=self.s|{'generation':2},result_scope=self.s)

    def test_external_stdio_harness_and_wrong_request_fields(self):
        import subprocess,sys
        self.answered()
        expected=self.read()
        def subprocess_read(payload):
            p=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).resolve().with_name('host_cli.py')),str(self.db)],
                             input=json.dumps(payload),capture_output=True,text=True,timeout=10)
            return p.returncode,json.loads(p.stdout)
        d={'op':'reply_read','scope':self.s,'cap':self.owner,'role':'owner','id':'request-one'}
        before=self.digest()
        self.assertEqual(subprocess_read(d),(0,{'ok':True,'result':expected}))
        self.assertEqual(subprocess_read(d|{'cap':self.worker}),(2,{'ok':False,'status':'REFUSED_OR_HOLD'}))
        self.assertEqual(subprocess_read(d|{'path':'unrelated.sqlite'}),(2,{'ok':False,'status':'REFUSED_OR_HOLD'}))
        self.assertEqual(before,self.digest())

if __name__=='__main__':
    unittest.main(verbosity=2)
