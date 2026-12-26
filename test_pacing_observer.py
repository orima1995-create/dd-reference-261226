import unittest,sqlite3,tempfile,pathlib,sys,secrets,time
import pacing_observer as o
ROOT=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'B-release'/'engine'))
from host_cli import LocalPort
from direct_core import Direct,Scope
class ObserverTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='fixture-b-host-');self.addCleanup(self.tmp.cleanup)
  self.path=pathlib.Path(self.tmp.name)/'b-host.sqlite3'
  self.owner,self.worker,self.app=(secrets.token_hex(32) for _ in range(3));self.scope=Scope('p','s1',1,0)
  self.port=LocalPort.create(self.path,self.owner,self.worker,self.scope,self.app);self.b=Direct(self.port)
  self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close)
  self.scope_d={'project':'p','seat':'s1','generation':1,'epoch':0}
 def m(self,enabled=True):
  return o.Observer(self.c,enabled=enabled)
 def work(self,rid='req1'):
  self.b.send(self.owner,self.scope,rid,'private-B-body',int(time.time()),30)
  self.b.claim(self.worker,self.scope,rid,{'request_id':rid},int(time.time()),20)
  self.b.reply(self.worker,self.scope,rid,'reply-'+rid,1,'private-B-answer',int(time.time()))
 def observe(self,m,case='case1',scope=None):
  scope=scope or self.scope_d
  m.register(case,scope)
  a=self.port.events(self.owner,self.scope,'owner',0);b=self.port.events(self.worker,self.scope,'seat',0)
  snapshot=self.port.snapshot(self.owner)
  return m.observe(case,scope,'owner',a,snapshot,observed_at=100),m.observe(case,scope,'seat',b,snapshot,observed_at=101)
 def test_off_no_schema_no_change_B(self):
  m=self.m(False);self.work()
  before=self.port.snapshot(self.owner)
  self.assertEqual(m.observe('case1',self.scope_d,'owner',[],before,observed_at=1)['status'],'OFF')
  self.assertEqual(self.c.execute("SELECT count(*) FROM sqlite_master WHERE type='table'").fetchone()[0],0)
  self.assertEqual(before,self.port.snapshot(self.owner))
 def test_real_B_metadata_and_no_fake_wake_pass(self):
  m=self.m();self.work();self.observe(m);r=m.report('case1')
  self.assertEqual(r['transport']['new_request_events'],1);self.assertEqual(r['transport']['reply_committed_events'],1)
  self.assertIsNone(r['actual_wakes']);self.assertIsNone(r['owner_passes']);self.assertIsNone(r['official_remaining'])
  self.assertNotIn('private-B',str(r));self.assertFalse(r['auto_stop'])
  self.observe(m);self.assertEqual(m.report('case1')['transport']['reply_committed_events'],1)
 def test_same_event_different_case_conflict_and_retained(self):
  m=self.m();self.work();self.observe(m,'case1');self.observe(m,'case2')
  self.assertEqual(m.report('case1')['status'],'UNKNOWN');self.assertEqual(m.report('case2')['status'],'UNKNOWN')
  self.assertEqual(self.c.execute('SELECT count(*) FROM observer_events').fetchone()[0],2)
 def test_observer_failure_never_changes_B(self):
  m=self.m();self.work();before=self.port.snapshot(self.owner);m.register('case1',self.scope_d)
  bad={'event_id':'x','body':'private'}
  r=m.observe('case1',self.scope_d,'owner',[bad],before,observed_at=1)
  self.assertEqual(r['status'],'UNKNOWN');self.assertEqual(before,self.port.snapshot(self.owner))
 def test_approval_and_stop_not_pass(self):
  m=self.m();m.register('case1',self.scope_d)
  self.port.approval_wait(self.owner,self.scope,'gate1','req1','OWNER_APPROVAL_REQUIRED',30)
  self.port.approval_confirm(self.app,self.scope,'gate1','receipt1','DENIED')
  ev=self.port.events(self.owner,self.scope,'owner',0)
  self.port.stop(self.owner,self.scope);sn=self.port.snapshot(self.owner)
  r=m.observe('case1',self.scope_d,'owner',ev,sn,observed_at=100)
  t=m.report('case1')
  self.assertEqual(t['transport']['approval_denied_events'],1);self.assertIsNone(t['owner_passes'])
  self.assertTrue(t['observed_stop']);self.assertFalse(t['auto_stop'])
 def test_incomplete_snapshot_unknown_and_no_metric_zero(self):
  m=self.m();m.register('case1',self.scope_d);r=m.observe('case1',self.scope_d,'owner',None,None,observed_at=1)
  self.assertEqual(r['status'],'UNKNOWN');self.assertIsNone(m.report('case1')['transport'])

 def test_signed_canonical_event_id_mismatch_and_missing_direction(self):
  m=self.m();self.work();m.register('case1',self.scope_d)
  owner=self.port.events(self.owner,self.scope,'owner',0);sn=self.port.snapshot(self.owner)
  m.observe('case1',self.scope_d,'owner',owner,sn,observed_at=1)
  self.assertIsNone(m.report('case1')['transport']['new_request_events'])
  changed=[{**owner[0],'event_id':'0'*64}]
  self.assertEqual(m.observe('case1',self.scope_d,'owner',changed,sn,observed_at=2)['status'],'UNKNOWN')
  self.assertIsNone(m.report('case1')['transport'])
 def test_observer_store_closed_B_continues(self):
  m=self.m();m.register('case1',self.scope_d);self.work();ev=self.port.events(self.owner,self.scope,'owner',0);sn=self.port.snapshot(self.owner)
  self.c.close()
  self.assertEqual(m.observe('case1',self.scope_d,'owner',ev,sn,observed_at=1)['status'],'UNKNOWN')
  self.work('req2')
  self.assertEqual(len(self.port.snapshot(self.owner)['records']),2)
 def test_combined_pacing_keeps_owner_pass_independent(self):
  sys.path.insert(0,str(ROOT/'Pacing'));import pacing_engine as e
  m=self.m();self.work();self.observe(m)
  pc=sqlite3.connect(':memory:');self.addCleanup(pc.close);e.initialize(pc);e.append_case(pc,'case1','p','research','deep','r')
  e.append_capture(pc,'case1',0,100,'r','UNKNOWN')
  r=m.combined_report('case1',pc,0,100);self.assertIsNone(r['owner_passes']);self.assertIsNone(r['pacing']['metrics']['pass_count'])
  other=sqlite3.connect(':memory:');self.addCleanup(other.close);e.initialize(other);e.append_case(other,'case1','other','research','deep','r');e.append_capture(other,'case1',0,100,'r','COMPLETE')
  self.assertIsNone(m.combined_report('case1',other,0,100)['pacing'])
 def test_scope_historical_not_current_generation(self):
  m=self.m();self.work();self.observe(m)
  self.port.stop(self.owner,self.scope)
  self.port.resume(self.owner,Scope('p','s1',1,1))
  current=Scope('p','s1',1,2);new={'project':'p','seat':'s1','generation':1,'epoch':2}
  m.register('nextcase',new)
  old=self.port.events(self.owner,current,'owner',0)
  self.assertEqual(m.observe('nextcase',new,'owner',old,self.port.snapshot(self.owner),observed_at=4)['status'],'UNKNOWN')
  self.assertIsNone(m.report('nextcase')['transport'])
 def test_B_unknown_delivery_retained_no_wake_or_pass(self):
  m=self.m();m.register('case1',self.scope_d)
  original=self.port.emit
  def fail(payload):raise OSError('synthetic emitter failure')
  self.port.emit=fail
  r=self.b.send(self.owner,self.scope,'reqU','private',int(time.time()),30)
  self.assertEqual(r['delivery'],'UNKNOWN');self.port.mark_unknown(self.owner,self.scope,'reqU')
  self.port.emit=original
  ev=self.port.events(self.owner,self.scope,'owner',0);sn=self.port.snapshot(self.owner)
  m.observe('case1',self.scope_d,'owner',ev,sn,observed_at=10);q=m.report('case1')
  self.assertEqual(q['transport']['delivery_unknown_events'],1);self.assertIsNone(q['actual_wakes']);self.assertIsNone(q['owner_passes']);self.assertTrue(q['actions'])
 def test_B_active_stop_work_unknown_not_physical_termination(self):
  m=self.m();m.register('case1',self.scope_d)
  self.b.send(self.owner,self.scope,'reqA','private',int(time.time()),30);self.b.claim(self.worker,self.scope,'reqA',{'request_id':'reqA'},int(time.time()),20)
  self.port.stop(self.owner,self.scope);ev=self.port.events(self.owner,self.scope,'owner',0);sn=self.port.snapshot(self.owner)
  m.observe('case1',self.scope_d,'owner',ev,sn,observed_at=10);q=m.report('case1')
  self.assertTrue(q['observed_stop']);self.assertEqual(q['transport']['work_unknown_events'],1);self.assertIsNone(q['owner_passes']);self.assertFalse(q['auto_stop'])
if __name__=='__main__':unittest.main()
