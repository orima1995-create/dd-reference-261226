import unittest,json,time,threading,concurrent.futures
from test_restart import Restart
class Offline(Restart):
 def test_worker_offline_gate_then_finite_reconnect(self):
  p=self.launch();self.rpc(p,'open');self.rpc(p,'send',id='req1',body='7+8');self.rpc(p,'claim',id='req1',hint={'request_id':'req1'});self.rpc(p,'reply',id='req1',reply_id='reply-req1',attempt=1,body='15');self.rpc(p,'send',id='req2',body='x');self.close(p);self.assertEqual(self.call('snapshot')['host_lifecycle'][1],0);self.assertIsNone(self.next());self.claim('req2',ok=False);self.send('req3',ok=False)
  q=self.launch()
  with concurrent.futures.ThreadPoolExecutor(1) as ex:
   future=ex.submit(self.call,'next',wait=3);time.sleep(.2);self.assertEqual(self.rpc(q,'open')['known_replies'],1);self.assertEqual(future.result(timeout=5)['hint'],{'request_id':'req2'})
  self.claim('req2');self.reply('req2');s=self.call('snapshot');self.assertEqual(s['receipts'],2);self.assertEqual(s['host_lifecycle'],[2,1]);self.close(q)
if __name__=='__main__':
 r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([Offline('test_worker_offline_gate_then_finite_reconnect')]));raise SystemExit(not r.wasSuccessful())
