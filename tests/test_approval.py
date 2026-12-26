import unittest,secrets,time,tempfile,pathlib
from test_local_host import Host
class Approval(Host):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='fixture-b-host-');self.addCleanup(self.t.cleanup);self.db=pathlib.Path(self.t.name)/'b-host.sqlite3';self.o=secrets.token_hex(24);self.w=secrets.token_hex(24);self.app=secrets.token_hex(24);self.s={'project':'local-task','seat':'seat-1','generation':1,'epoch':0};self.call('init',owner=self.o,worker=self.w,approval_app=self.app)
 def wait(self,gate='gate-D',rid='req-D',ttl=600,**kw):return self.call('approval_wait',gate_id=gate,request_id=rid,cause='OWNER_APPROVAL_REQUIRED',ttl=ttl,cap=self.o,**kw)
 def approve(self,gate='gate-D',receipt='app-receipt-D',**kw):return self.call('approval_confirm',**({'gate_id':gate,'receipt_id':receipt,'cap':self.app}|kw))
 def gate_send(self,gate='gate-D',rid='req-D',**kw):return self.call('guarded_send',gate_id=gate,id=rid,body='7+8',cap=self.o,**kw)
 def status(self,gate='gate-D',**kw):return self.call('approval_status',gate_id=gate,cap=self.o,**kw)
 def test_wait_notice_dedup_and_app_only(self):
  self.wait();self.assertTrue(self.wait()['duplicate']);ev=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(x['kind'],x['gate_id'],x['request_id'],x['cause']) for x in ev],[('APPROVAL_REQUIRED','gate-D','req-D','OWNER_APPROVAL_REQUIRED')]);self.assertEqual(ev[0]['expires_utc']-ev[0]['event_utc'],600);self.assertEqual(self.call('events',cap=self.o,direction='owner',cursor=ev[-1]['cursor'])['events'],[]);self.assertEqual(self.call('events',direction='seat')['events'],[]);self.approve(cap=self.o,ok=False);self.approve(cap=self.w,ok=False);self.gate_send(ok=False);self.send('req-D',ok=False);self.assertEqual(self.call('snapshot')['receipts'],0)
 def test_independent_branch_continues_only_approved_D_then_Z(self):
  self.wait();self.gate_send(ok=False);self.send('req-E');self.claim('req-E');self.reply('req-E');self.assertEqual(self.status()['state'],'WAITING');self.assertEqual(self.call('snapshot')['receipts'],1) # Z intentionally not sent by harness
  self.approve();self.assertTrue(self.approve()['duplicate']);self.gate_send(rid='wrong-id',ok=False);self.gate_send();self.assertTrue(self.gate_send()['duplicate']);self.claim('req-D');self.reply('req-D');self.assertEqual(self.status()['state'],'CONSUMED');self.send('req-Z');self.claim('req-Z');self.reply('req-Z');s=self.call('snapshot');self.assertEqual(s['receipts'],3);self.assertEqual([x['state'] for x in s['records']],['REPLIED']*3);e=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual(sum(x['kind']=='APPROVAL_REQUIRED' for x in e),1);self.assertEqual(sum(x['kind']=='APPROVAL_CONFIRMED' for x in e),1)
 def test_expiry_stop_generation_and_collision(self):
  self.wait(ttl=1);time.sleep(1.2);self.approve(ok=False);self.gate_send(ok=False);self.assertEqual(self.status()['state'],'EXPIRED');self.wait('gate-X','req-X');self.approve('gate-X',scope={**self.s,'generation':2},ok=False);self.approve('gate-X');self.approve('gate-X','other-receipt',ok=False);self.call('stop');self.gate_send('gate-X','req-X',ok=False);self.approve('gate-X',ok=False);self.assertEqual(self.status('gate-X')['state'],'STALE_OR_STOPPED');self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};self.gate_send('gate-X','req-X',ok=False);self.assertEqual(self.call('snapshot')['receipts'],0)
 def test_no_auto_send_and_cross_gate_receipt(self):
  self.wait();self.wait('gate-E','req-E');self.approve();self.approve('gate-E',receipt='app-receipt-D',ok=False);self.assertEqual(self.call('snapshot')['receipts'],0);self.gate_send('gate-E','req-E',ok=False);self.send('req-E',ok=False);self.assertEqual(self.status('gate-E')['state'],'WAITING')
 def test_app_capability_must_be_distinct(self):
  from host_cli import LocalPort,Scope
  from direct_core import Refused
  with tempfile.TemporaryDirectory(prefix='fixture-b-host-') as t:
   p=pathlib.Path(t)/'b-host.sqlite3';self.assertRaises(Refused,LocalPort.create,p,self.o,self.w,Scope(**self.s),self.o);self.assertFalse(p.exists())
 def test_denied_and_commit_rollback(self):
  import sqlite3
  self.wait('gate-no','req-no');self.call('approval_reject',gate_id='gate-no',receipt_id='deny-receipt',cap=self.app);self.gate_send('gate-no','req-no',ok=False);self.approve('gate-no',receipt='deny-receipt',ok=False);self.assertEqual(self.status('gate-no')['state'],'DENIED');self.wait();self.approve();c=sqlite3.connect(self.db)
  try:
   with c:c.execute("create trigger fault_gate before update of status on approval_waits when NEW.status='CONSUMED' begin select raise(abort,'synthetic commit fault');end")
  finally:c.close()
  self.gate_send(ok=False);self.assertEqual(self.call('snapshot')['receipts'],0);self.assertEqual(self.call('snapshot')['records'],[]);self.assertEqual(self.status()['state'],'APPROVED')
if __name__=='__main__':
 names=('test_wait_notice_dedup_and_app_only','test_independent_branch_continues_only_approved_D_then_Z','test_expiry_stop_generation_and_collision','test_no_auto_send_and_cross_gate_receipt','test_app_capability_must_be_distinct','test_denied_and_commit_rollback');u=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(Approval(n) for n in names));raise SystemExit(not u.wasSuccessful())


