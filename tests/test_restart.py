import unittest,subprocess,sys,json,sqlite3,pathlib,secrets,hashlib,shutil,tempfile
from test_local_host import Host
ROOT=pathlib.Path(__file__).resolve().parent
class Restart(Host):
 def launch(self):
  p=subprocess.Popen([sys.executable,'-B',str(ROOT/'host_daemon.py'),str(self.db)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);self.addCleanup(self.kill,p);return p
 def kill(self,p):
  if p.poll() is None:p.terminate();p.wait(timeout=5)
  for f in (p.stdin,p.stdout,p.stderr):
   if f:f.close()
 def rpc(self,p,op,ok=True,**kw):
  data={'op':op,'scope':self.s,'cap':self.o if op in ('open','close','send','stop','resume','snapshot','observe') else self.w,**kw};p.stdin.write(json.dumps(data)+'\n');p.stdin.flush();out=json.loads(p.stdout.readline());self.assertEqual(out['ok'],ok);return out.get('result')
 def close(self,p):self.rpc(p,'close');self.assertEqual(p.wait(timeout=5),0)
 def test_known_restart_reconcile_and_cursor(self):
  p=self.launch();self.assertEqual(self.rpc(p,'open')['known_receipts'],0);self.rpc(p,'send',id='req1',body='7+8');self.rpc(p,'claim',id='req1',hint={'request_id':'req1'});self.rpc(p,'reply',id='req1',reply_id='reply-req1',attempt=1,body='15');e=self.rpc(p,'events',cap=self.o,direction='owner')['events'];self.rpc(p,'send',id='req2',body='8+9');self.close(p)
  q=self.launch();self.assertNotEqual(p.pid,q.pid);r=self.rpc(q,'open');self.assertEqual((r['known_receipts'],r['known_replies'],r['unresolved_active'],r['extra_emit']),(2,1,0,0));self.assertEqual(self.rpc(q,'events',cap=self.o,direction='owner')['events'],e);self.assertEqual(self.rpc(q,'events',cap=self.o,direction='owner',cursor=e[-1]['cursor'])['events'],[]);self.assertEqual(self.rpc(q,'next')['hint'],{'request_id':'req2'});self.rpc(q,'claim',id='req2',hint={'request_id':'req2'});self.rpc(q,'reply',id='req2',reply_id='reply-req2',attempt=1,body='17');self.assertEqual(self.rpc(q,'snapshot')['receipts'],2);self.close(q)
 def test_active_restart_persistent_hold_other_seat(self):
  other=secrets.token_hex(24);s2={**self.s,'seat':'seat-2'};c=sqlite3.connect(self.db)
  try:
   with c:c.execute('insert into authority values(?,?,?,?,?,0)',(s2['project'],s2['seat'],1,0,hashlib.sha256(other.encode()).hexdigest()))
  finally:c.close()
  p=self.launch();self.rpc(p,'open');self.rpc(p,'send',id='req1',body='7+8');self.rpc(p,'claim',id='req1',hint={'request_id':'req1'});self.close(p)
  q=self.launch();self.assertEqual(self.rpc(q,'open')['unresolved_active'],1);self.rpc(q,'reply',id='req1',reply_id='reply-req1',attempt=1,body='15',ok=False);self.rpc(q,'next',ok=False);self.rpc(q,'send',id='req2',body='x');self.rpc(q,'claim',id='req2',hint={'request_id':'req2'},ok=False);self.rpc(q,'send',scope=s2,id='other-1',body='x');self.rpc(q,'claim',scope=s2,cap=other,id='other-1',hint={'request_id':'other-1'});self.rpc(q,'reply',scope=s2,cap=other,id='other-1',reply_id='reply-other-1',attempt=1,body='y');e=self.rpc(q,'events',cap=self.o,direction='owner')['events'];self.assertEqual([(x['kind'],x['request_id']) for x in e],[('WORK_UNKNOWN','req1')]);self.assertEqual(self.rpc(q,'snapshot')['holds'][0]['status'],'UNRESOLVED_HOLD');self.rpc(q,'stop');self.s={**self.s,'epoch':1};self.rpc(q,'resume');self.s={**self.s,'epoch':2};self.rpc(q,'next',ok=False);self.rpc(q,'claim',scope={**self.s,'epoch':0},id='req1',hint={'request_id':'req1'},ok=False);self.close(q)
  self.call('next',ok=False) # persistent gate also applies direct CLI
 def test_reopen_rejects_tampered_receipt_and_unauthorized(self):
  self.send('req1');c=sqlite3.connect(self.db)
  try:
   with c:c.execute("update receipts set payload='{}' where id='req1'")
  finally:c.close()
  p=self.launch();self.rpc(p,'open',cap=self.w,ok=False);self.rpc(p,'open',ok=False);self.rpc(p,'send',id='req2',body='x',ok=False)
 def test_db_copy_marker_rejected(self):
  with tempfile.TemporaryDirectory(prefix='fixture-b-host-') as raw:
   path=pathlib.Path(raw)/'b-host.sqlite3';shutil.copy2(self.db,path);r=subprocess.run([sys.executable,'-B',str(ROOT/'host_cli.py'),str(path)],input=json.dumps({'op':'reconcile_restart','cap':self.o}),text=True,capture_output=True,timeout=10);self.assertEqual(r.returncode,2);self.assertFalse(json.loads(r.stdout)['ok'])
if __name__=='__main__':
 suite=unittest.TestSuite(Restart(n) for n in ('test_known_restart_reconcile_and_cursor','test_active_restart_persistent_hold_other_seat','test_reopen_rejects_tampered_receipt_and_unauthorized','test_db_copy_marker_rejected'));res=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(not res.wasSuccessful())
