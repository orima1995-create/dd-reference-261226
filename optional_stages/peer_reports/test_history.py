import unittest,time
from test_local_host import Host
class History(Host):
 def test_owner_unread_reply_survives_stop_resume(self):
  self.send('req1');self.claim('req1');self.reply('req1');self.call('stop');events=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(e['kind'],e['request_id']) for e in events],[('REPLY_COMMITTED','req1')]);self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};again=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual(again,events);self.assertEqual(self.call('events',cap=self.o,direction='owner',cursor=events[-1]['cursor'])['events'],[])
 def test_active_stop_expired_unresolved_visible(self):
  self.send('req1');self.claim('req1',lease=1);self.call('stop');time.sleep(1.2);self.s={**self.s,'epoch':1};self.call('resume');self.s={**self.s,'epoch':2};e=self.call('events',cap=self.o,direction='owner')['events'];self.assertEqual([(x['kind'],x['request_id']) for x in e],[('WORK_UNKNOWN','req1')]);self.send('req2');self.assertIsNone(self.next());self.claim('req2',ok=False);snap=self.call('snapshot');self.assertEqual(snap['records'][0]['state'],'ACTIVE');self.assertEqual(snap['holds'][0]['status'],'UNRESOLVED_HOLD');self.assertEqual(self.call('events',cap=self.o,direction='owner',cursor=e[-1]['cursor'])['events'],[]);self.claim('req1',ok=False)
 def test_other_seat_continues_and_owner_scope_separation(self):
  import sqlite3,secrets,hashlib
  other=secrets.token_hex(24);s2={**self.s,'seat':'seat-2'}
  # Explicit synthetic fixture provisioning only, not a production registration API.
  c=sqlite3.connect(self.db)
  try:
   with c:c.execute('insert into authority values(?,?,?,?,?,0)',(s2['project'],s2['seat'],1,0,hashlib.sha256(other.encode()).hexdigest()))
  finally:c.close()
  self.send('req1');self.claim('req1');self.call('stop');self.call('events',direction='seat',ok=False);self.call('send',scope=s2,id='req2',body='7+8');self.call('claim',scope=s2,cap=other,id='req2',hint={'request_id':'req2'});self.call('reply',scope=s2,cap=other,id='req2',reply_id='reply-req2',attempt=1,body='15');a=self.call('events',cap=self.o,direction='owner')['events'];b=self.call('events',cap=self.o,direction='owner',scope=s2)['events'];self.assertEqual([(x['kind'],x['request_id']) for x in a],[('WORK_UNKNOWN','req1')]);self.assertEqual([(x['kind'],x['request_id']) for x in b],[('REPLY_COMMITTED','req2')]);self.call('events',cap=other,direction='owner',scope=s2,ok=False)
if __name__=='__main__':
 suite=unittest.TestSuite([History('test_owner_unread_reply_survives_stop_resume'),History('test_active_stop_expired_unresolved_visible'),History('test_other_seat_continues_and_owner_scope_separation')]);r=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(not r.wasSuccessful())
