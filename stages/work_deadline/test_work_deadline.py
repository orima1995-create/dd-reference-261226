import unittest,tempfile,pathlib,sqlite3,secrets,json
from unittest.mock import patch
from contextlib import closing
from work_deadline import run,Refused
from host_cli import LocalPort

class Deadline(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory(prefix='fixture-b-host-deadline-');self.addCleanup(self.temp.cleanup)
  self.path=pathlib.Path(self.temp.name)/'b-host.sqlite3';self.now=1000
  self.owner,self.worker,self.app=(secrets.token_hex(32) for _ in range(3));self.scope=dict(project='fixture',seat='one',generation=1,epoch=0)
  f=patch('time.time',lambda:self.now);f.start();self.addCleanup(f.stop)
  run(self.path,dict(op='init',scope=self.scope,owner=self.owner,worker=self.worker,approval_app=self.app))
 def call(self,op,cap=None,**fields):return run(self.path,dict(op=op,scope=self.scope,cap=cap or self.owner,**fields))
 def send(self,**kw):return self.call('send',id='request-1',body='synthetic arithmetic',ttl=30,**kw)
 def claim(self,**kw):return self.call('claim',self.worker,id='request-1',hint={'request_id':'request-1'},**kw)
 def reply(self,**kw):return self.call('reply',self.worker,id='request-1',reply_id='reply-1',attempt=1,body='35',**kw)
 def test_32_seconds_explicit_finite_work(self):
  self.assertEqual(self.send(work_deadline=1060)['delivery'],'SAVED');self.now=1004;self.assertEqual(self.claim(lease=50)['lease_until'],1054);self.now=1032;self.assertEqual(self.reply(),{'stored':True,'duplicate':False})
  events=self.call('events',direction='owner',cursor=0)['events'];self.assertEqual([e['kind'] for e in events],['REPLY_COMMITTED']);self.assertEqual(events[0]['request_id'],'request-1')
  self.assertEqual(self.reply(),{'stored':True,'duplicate':True});self.assertEqual(len(self.call('events',direction='owner',cursor=0)['events']),1)
 def test_unclaimed_expiry_not_extended(self):
  self.send(work_deadline=1060);self.now=1030;self.assertIsNone(self.call('next',self.worker)['hint']);self.assertRaises(Refused,self.claim,lease=50)
 def test_work_expiry_never_releases_active(self):
  self.send(work_deadline=1040);self.now=1001;self.assertEqual(self.claim(lease=90)['lease_until'],1040);self.now=1040;self.assertRaises(Refused,self.reply);self.assertIsNone(self.call('next',self.worker)['hint']);self.assertTrue(self.call('observe',id='request-1')['lease_expired'])
 def test_legacy_default_30_and_lease_guard(self):
  self.send();self.now=1004;self.assertRaises(Refused,self.claim,lease=31);self.assertEqual(self.claim(lease=30)['lease_until'],1030);self.now=1032;self.assertRaises(Refused,self.reply)
 def test_bound_and_budget_collision(self):
  for bad in (1029,1091,1060.0,True):self.assertRaises(Refused,self.send,work_deadline=bad)
  self.send(work_deadline=1060);self.assertRaises(Refused,self.send,work_deadline=1070);self.assertRaises(Refused,self.send);self.assertRaises(Refused,self.claim,lease=91)
 def test_stop_after_claim_no_late_reply(self):
  self.send(work_deadline=1060);self.now=1004;self.claim(lease=50);self.now=1032;self.call('stop');self.assertRaises(Refused,self.reply);self.assertRaises(Refused,self.claim,lease=50)
 def test_wrong_scope_cap_hint_and_missing_receipt(self):
  self.send(work_deadline=1060);self.now=1004;self.assertRaises(Refused,self.call,'claim',self.owner,id='request-1',hint={'request_id':'request-1'},lease=50)
  self.assertRaises(Refused,self.call,'claim',self.worker,id='request-1',hint={'request_id':'different'},lease=50)
  with closing(sqlite3.connect(self.path,isolation_level=None)) as c:c.execute('DELETE FROM receipts')
  self.assertRaises(Refused,self.claim,lease=50);self.assertIsNone(self.call('next',self.worker)['hint'])
 def test_unknown_delivery_blocks_claim_even_with_receipt(self):
  self.send(work_deadline=1060)
  with closing(sqlite3.connect(self.path,isolation_level=None)) as c:c.execute("UPDATE records SET record=json_set(record,'$.delivery','UNKNOWN')")
  self.assertRaises(Refused,self.claim,lease=50);self.assertIsNone(self.call('next',self.worker)['hint'])
 def test_guarded_send_approval_unchanged(self):
  self.call('approval_wait',gate_id='gate-1',request_id='request-1',cause='OWNER_APPROVAL_REQUIRED',ttl=60)
  fields=dict(id='request-1',body='synthetic arithmetic',ttl=30,work_deadline=1060,gate_id='gate-1')
  self.assertRaises(Refused,self.call,'guarded_send',**fields);self.assertRaises(Refused,self.send,work_deadline=1060)
  self.call('approval_confirm',self.app,gate_id='gate-1',receipt_id='approval-1');self.assertEqual(self.call('guarded_send',**fields)['delivery'],'SAVED')
 def test_restart_unresolved_holds_no_renewal(self):
  self.send(work_deadline=1060);self.claim(lease=50);p=LocalPort(self.path);p.close_host(self.owner);self.assertEqual(p.reconcile_restart(self.owner)['unresolved_active'],1);self.assertRaises(Refused,self.reply)
 def test_nonstage_directory_refused(self):
  with tempfile.TemporaryDirectory(prefix='fixture-b-host-plain-') as t:
   with self.assertRaises(Refused):run(pathlib.Path(t)/'b-host.sqlite3',dict(op='init',scope=self.scope,owner=self.owner,worker=self.worker))
 def test_guarded_work_deadline_cannot_outlive_approval_window(self):
  self.call('approval_wait',gate_id='gate-1',request_id='request-1',cause='OWNER_APPROVAL_REQUIRED',ttl=45)
  self.call('approval_confirm',self.app,gate_id='gate-1',receipt_id='approval-1')
  fields=dict(id='request-1',body='synthetic arithmetic',ttl=30,gate_id='gate-1')
  self.assertRaises(Refused,self.call,'guarded_send',**fields,work_deadline=1060)
  self.assertEqual(self.call('guarded_send',**fields,work_deadline=1045)['delivery'],'SAVED')
