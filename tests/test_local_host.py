import unittest,tempfile,subprocess,pathlib,json,secrets,sys,sqlite3,time,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
class Host(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory(prefix='fixture-b-host-');self.addCleanup(self.t.cleanup);self.db=pathlib.Path(self.t.name)/'b-host.sqlite3';self.o=secrets.token_hex(24);self.w=secrets.token_hex(24);self.s={'project':'local-task','seat':'seat-1','generation':1,'epoch':0};self.call('init',owner=self.o,worker=self.w)
 def call(self,op,ok=True,**kw):
  payload={'op':op,'scope':self.s,'cap':self.o if op in ('send','stop','resume','snapshot','observe') else self.w,**kw};r=subprocess.run([sys.executable,'-B',str(ROOT/'host_cli.py'),str(self.db)],input=json.dumps(payload),text=True,capture_output=True,timeout=15);self.assertEqual(r.returncode,0 if ok else 2,r.stdout+r.stderr);out=json.loads(r.stdout);self.assertEqual(out['ok'],ok);return out.get('result')
 def send(self,id,body='7+8',ttl=30,**kw):return self.call('send',id=id,body=body,ttl=ttl,**kw)
 def next(self):return self.call('next',wait=0)['hint']
 def claim(self,id,**kw):return self.call('claim',id=id,**({'hint':{'request_id':id},'lease':30}|kw))
 def reply(self,id,**kw):return self.call('reply',id=id,reply_id='reply-'+id,attempt=1,body='15',**kw)
 def test_durable_two_rounds_no_A(self):
  self.send('req1');self.send('req2');self.assertEqual(self.next(),{'request_id':'req1'});q=self.claim('req1');self.assertEqual(q['body'],'7+8');self.assertIsNone(self.next());self.reply('req1');self.assertEqual(self.next(),{'request_id':'req2'});self.claim('req2');self.reply('req2');self.assertIsNone(self.next());s=self.call('snapshot');self.assertEqual(s['receipts'],2);self.assertEqual([x['state'] for x in s['records']],['REPLIED','REPLIED']);self.assertEqual([x['reply_id'] for x in s['records']],['reply-req1','reply-req2'])
 def test_auth_duplicate_wrong_scope(self):
  self.send('req1');self.assertTrue(self.send('req1')['duplicate']);self.send('req1',body='changed',ok=False);self.call('next',cap=self.o,ok=False);self.claim('req1',cap=secrets.token_hex(24),ok=False);self.claim('req1',scope={**self.s,'generation':2},ok=False);self.claim('req1',hint={'request_id':'other'},ok=False);self.claim('req1');self.reply('req1');self.assertTrue(self.reply('req1')['duplicate']);self.assertEqual(self.call('snapshot')['receipts'],1)
 def test_stop_resume_no_old_receipt(self):
  self.send('req1');self.call('stop');self.call('next',ok=False);self.claim('req1',ok=False);self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};self.assertIsNone(self.next());self.claim('req1',ok=False);self.send('req2');self.claim('req2');self.reply('req2');s=self.call('snapshot');self.assertEqual([r['state'] for r in s['records']],['PENDING','REPLIED']);self.assertEqual(s['receipts'],2)
 def test_expiry_and_finite_wait(self):
  self.send('req1',ttl=1);time.sleep(1.2);self.assertIsNone(self.next());self.claim('req1',ok=False);a=time.monotonic();self.assertIsNone(self.call('next',wait=1)['hint']);self.assertLess(time.monotonic()-a,3);self.call('next',wait=11,ok=False)
 def test_restart_unknown_receipt_and_no_resend(self):
  # Same synthetic DB across new CLI process, inject loss only in local port as fault fixture.
  from host_cli import LocalPort,Scope
  from direct_core import Direct
  p=LocalPort(self.db);core=Direct(p);s=Scope(**self.s);original=p.emit
  def ack_lost(payload):original(payload);raise OSError('synthetic ack loss')
  p.emit=ack_lost;out=core.send(self.o,s,'req1','7+8',int(time.time()));self.assertEqual(out['delivery'],'UNKNOWN');self.assertEqual(self.next(),{'request_id':'req1'});self.claim('req1');self.reply('req1');self.assertEqual(self.call('observe',id='req1')['work'],'REPLIED');self.assertEqual(self.call('observe',id='req1')['delivery'],'UNKNOWN');self.assertTrue(self.send('req1')['duplicate']);self.assertEqual(self.call('snapshot')['receipts'],1)
 def test_missing_receipt_no_fallback(self):
  from host_cli import LocalPort,Scope
  from direct_core import Direct
  p=LocalPort(self.db);p.emit=lambda _: (_ for _ in ()).throw(OSError('synthetic emit lost'));out=Direct(p).send(self.o,Scope(**self.s),'req1','7+8',int(time.time()));self.assertEqual(out['delivery'],'UNKNOWN');self.send('req2');self.assertIsNone(self.next());self.claim('req1',ok=False);self.claim('req2',ok=False);self.assertEqual(self.call('snapshot')['receipts'],1)
 def test_clock_rollback_fail_closed(self):
  with sqlite3.connect(self.db) as c:c.execute('update host set clock=?',(int(time.time())+60,))
  # close the fixture connection before temporary directory cleanup
  c.close();self.call('snapshot',ok=False);self.send('req1',ok=False)
 def test_events_two_directions_no_dup_and_cursor(self):
  self.send('req1');self.send('req2');self.assertTrue(self.send('req2')['duplicate']);seat=self.call('events',direction='seat',cursor=0)['events'];self.assertEqual([e['kind'] for e in seat],['NEW_REQUEST','NEW_REQUEST']);self.assertTrue(all(set(e)=={'cursor','event_id','kind','request_id'} for e in seat));self.assertEqual(self.call('events',direction='seat',cursor=seat[-1]['cursor'])['events'],[]);self.call('events',direction='owner',ok=False);self.claim('req1');self.reply('req1');self.reply('req1');owner=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(e['kind'],e['request_id']) for e in owner],[('REPLY_COMMITTED','req1')]);seat2=self.call('events',direction='seat',cursor=seat[-1]['cursor'])['events'];self.assertEqual([(e['kind'],e['request_id']) for e in seat2],[('NEXT_READY','req2')]);self.assertEqual(self.call('events',cap=self.o,direction='owner',cursor=owner[-1]['cursor'])['events'],[]);self.claim('req2');self.reply('req2');self.assertEqual(len(self.call('events',cap=self.o,direction='owner')['events']),2)
 def test_unknown_event_persistent_and_no_extra_receipt(self):
  from host_cli import LocalPort,Scope
  from direct_core import Direct
  p=LocalPort(self.db);p.emit=lambda _: (_ for _ in ()).throw(OSError('synthetic lost'));out=Direct(p).send(self.o,Scope(**self.s),'req1','7+8',int(time.time()),ttl=1);self.assertEqual(out['delivery'],'UNKNOWN');time.sleep(1.2);events=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(e['kind'],e['request_id']) for e in events],[('DELIVERY_UNKNOWN','req1')]);self.assertEqual(events,self.call('events',cap=self.o,direction='owner')['events']);self.assertEqual(self.call('events',direction='seat')['events'],[]);self.assertEqual(self.call('snapshot')['receipts'],0)
 def test_resume_event_current_epoch(self):
  self.send('req1');self.call('stop');self.call('events',direction='seat',ok=False);self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};events=self.call('events',direction='seat')['events'];self.assertEqual([(e['kind'],e['request_id']) for e in events],[('SEAT_RESUMED',None)]);self.assertIsNone(self.next())
 def test_work_unknown_event_and_repeated_pull(self):
  self.send('req1');self.claim('req1',lease=1);time.sleep(1.2);e=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(x['kind'],x['request_id']) for x in e],[('WORK_UNKNOWN','req1')]);self.assertEqual(e,self.call('events',cap=self.o,direction='owner')['events']);self.reply('req1',ok=False);self.assertEqual(self.call('events',cap=self.o,direction='owner',cursor=e[-1]['cursor'])['events'],[]);self.assertEqual(self.call('snapshot')['receipts'],1)
if __name__=='__main__':unittest.main(verbosity=2)

