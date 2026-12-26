import unittest
from test_approval import Approval
class ScopeHistory(Approval):
 def test_old_new_approval_scope_cursor(self):
  s0=dict(self.s);self.wait();first=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual(first[0]['scope'],s0);cursor=first[-1]['cursor'];self.call('stop');self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};s2=dict(self.s);self.wait('gate-new','req-new');both=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(x['gate_id'],x['scope']) for x in both],[('gate-D',s0),('gate-new',s2)]);new=self.call('events',cap=self.o,direction='owner',cursor=cursor)['events'];self.assertEqual(new,[both[-1]]);self.approve(scope=s0,ok=False);self.gate_send(ok=False);self.approve('gate-new','receipt-new');self.gate_send('gate-new','req-new');self.assertEqual(self.call('snapshot')['receipts'],1);again=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual(len({x['event_id'] for x in again}),3);self.assertTrue(all(set(x['scope'])=={'project','seat','generation','epoch'} for x in again))
if __name__=='__main__':
 u=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([ScopeHistory('test_old_new_approval_scope_cursor')]));raise SystemExit(not u.wasSuccessful())
