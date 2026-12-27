"""Managed epoch enforcement while leaving unextended legacy fixtures compatible."""
import unittest,secrets,tempfile,pathlib
from direct_core import Refused
from host_cli import run
from test_peer_signals import PeerSignals

class ManagedEpoch(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(prefix='fixture-b-host-');self.addCleanup(self.t.cleanup)
        self.db=pathlib.Path(self.t.name)/'b-host.sqlite3'
        self.o,self.w=(secrets.token_hex(24) for _ in range(2))
        self.s={'project':'project-one','seat':'seat-one','generation':1,'epoch':0}
        self.call('init',owner=self.o,worker=self.w,managed_epoch=True)
    def call(self,op,**kw):
        return run(self.db,{'op':op,'scope':self.s,'cap':self.o,**kw})
    def test_managed_old_cap_denied_all_worker_routes_until_renew(self):
        self.call('stop');self.call('resume',scope=self.s|{'epoch':1});self.s=self.s|{'epoch':2}
        self.call('send',id='request-new',body='work')
        for op,extra in [('next',{}),('claim',{'id':'request-new','hint':{'request_id':'request-new'}}),
                         ('reply',{'id':'request-new','reply_id':'reply-one','attempt':1,'body':'answer'}),
                         ('reply_read',{'id':'request-new','role':'worker'})]:
            with self.subTest(op=op),self.assertRaises(Refused):self.call(op,cap=self.w,**extra)
        fresh=secrets.token_hex(24)
        self.call('reader_renew',role='owner',new_worker_cap=fresh)
        self.assertEqual(self.call('next',cap=fresh)['hint'],{'request_id':'request-new'})
        self.call('claim',cap=fresh,id='request-new',hint={'request_id':'request-new'})
        self.call('reply',cap=fresh,id='request-new',reply_id='reply-one',attempt=1,body='answer')
        self.assertEqual(self.call('reply_read',cap=fresh,id='request-new',role='worker')['body'],'answer')
        with self.assertRaises(Refused):self.call('next',cap=self.w)
    def test_missing_management_registry_refuses_worker(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('DROP TABLE managed_epoch_seats')
        with self.assertRaises(Refused):self.call('next',cap=self.w)
    def test_managed_flag_must_be_explicit_bool(self):
        with tempfile.TemporaryDirectory(prefix='fixture-b-host-') as d:
            db=pathlib.Path(d)/'b-host.sqlite3'
            with self.assertRaises(Refused):
                run(db,{'op':'init','scope':self.s,'owner':self.o,'worker':self.w,'managed_epoch':'false'})
            self.assertFalse(db.exists())

class ManagedPeer(PeerSignals):
    def test_peer_setup_manages_both_new_and_existing_scope(self):
        for s,cap in [(self.sa,self.a),(self.sb,self.b)]:
            self.call('stop',scope=s);self.call('resume',scope=s|{'epoch':1});current=s|{'epoch':2}
            self.call('send',scope=current,id='direct-'+s['seat'],body='new work')
            with self.assertRaises(Refused):
                self.call('claim',scope=current,cap=cap,id='direct-'+s['seat'],hint={'request_id':'direct-'+s['seat']})
            fresh=secrets.token_hex(24)
            self.call('reader_renew',scope=current,role='owner',new_worker_cap=fresh)
            self.call('claim',scope=current,cap=fresh,id='direct-'+s['seat'],hint={'request_id':'direct-'+s['seat']})
            self.call('reply',scope=current,cap=fresh,id='direct-'+s['seat'],reply_id='reply-'+s['seat'],attempt=1,body='done')
            with self.assertRaises(Refused):self.call('next',scope=current,cap=cap)

if __name__=='__main__':
    tests=[(ManagedEpoch,'test_managed_old_cap_denied_all_worker_routes_until_renew'),(ManagedEpoch,'test_managed_flag_must_be_explicit_bool'),(ManagedEpoch,'test_missing_management_registry_refuses_worker'),(ManagedPeer,'test_peer_setup_manages_both_new_and_existing_scope')]
    r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(k(n) for k,n in tests));raise SystemExit(not r.wasSuccessful())
