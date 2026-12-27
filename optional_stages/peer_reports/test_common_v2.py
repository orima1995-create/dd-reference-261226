"""Independent QA counterexamples and explicit epoch renewal regression."""
import unittest,sqlite3,json,secrets,hashlib
from contextlib import closing
from direct_core import Refused
from test_canonical_reply import CanonicalReplyRead
from test_peer_signals import PeerSignals

class ReplyV2(CanonicalReplyRead):
    def test_reordered_scope_valid_but_missing_event_never_hidden(self):
        self.answered()
        self.edit_record(lambda r:r.update(scope=dict(reversed(list(r['scope'].items())))))
        self.assertEqual(self.page()['items'][0]['body'],'Canonical reply')
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("delete from events where request_id='request-one' and kind='REPLY_COMMITTED'")
        with self.assertRaises(Refused):self.page()
    def test_bool_record_scope_denied(self):
        self.answered()
        self.edit_record(lambda r:r['scope'].update(generation=True,epoch=False))
        with self.assertRaises(Refused):self.read()
        with self.assertRaises(Refused):self.page()
    def test_malformed_receipt_id_and_missing_new_request_event(self):
        self.answered()
        with closing(sqlite3.connect(self.db)) as c,c:
            original=c.execute("select event_id from receipts where id='request-one'").fetchone()[0]
            c.execute("update receipts set event_id='not-a-real-receipt-id' where id='request-one'")
        with self.assertRaises(Refused):self.read()
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("update receipts set event_id=? where id='request-one'",(original,))
            c.execute("delete from events where request_id='request-one' and kind='NEW_REQUEST'")
        with self.assertRaises(Refused):self.read()
    def test_current_epoch_needs_explicit_worker_cap_renewal(self):
        self.answered()
        self.call('stop')
        self.call('resume',scope=self.s|{'epoch':1})
        self.s=self.s|{'epoch':2}
        # Legacy Direct's original behavior is retained, but new read/peer API rejects stale epoch capability.
        self.answered('request-new','new canonical')
        with self.assertRaises(Refused):
            self.call('reply_read',id='request-new',role='worker',cap=self.worker)
        self.assertEqual(self.read('request-new')['body'],'new canonical')
        fresh=secrets.token_hex(24)
        with self.assertRaises(Refused):
            self.call('reader_renew',role='owner',cap=self.worker,new_worker_cap=fresh)
        with self.assertRaises(Refused):
            self.call('reader_renew',role='owner',new_worker_cap=self.worker)
        self.call('reader_renew',role='owner',new_worker_cap=fresh)
        self.assertEqual(self.call('reply_read',id='request-new',role='worker',cap=fresh)['body'],'new canonical')
        with self.assertRaises(Refused):
            self.call('reply_read',id='request-new',role='worker',cap=self.worker)
        with self.assertRaises(Refused):
            self.call('reply',id='request-new',reply_id='reply-request-new',attempt=1,body='new canonical',cap=self.worker)

class PeerV2(PeerSignals):
    def test_reauthorized_pair_requires_new_cap_and_current_owner(self):
        self.emit()
        self.call('stop',scope=self.sb);self.call('resume',scope=self.sb|{'epoch':1})
        sb2=self.sb|{'epoch':2}
        with self.assertRaises(Refused):self.emit('sig-stale','PROGRESS','owner',scope=sb2,cap=self.b,impact='x',evidence_ref='ref-one')
        fresh=secrets.token_hex(24)
        with self.assertRaises(Refused):self.call('reader_renew',scope=sb2,role='owner',cap=self.b,new_worker_cap=fresh)
        self.call('reader_renew',scope=sb2,role='owner',new_worker_cap=fresh)
        with self.assertRaises(Refused):self.emit('new-one',target=sb2)
        with self.assertRaises(Refused):self.call('peer_reauthorize',role='owner',cap=self.a,target_scope=sb2)
        self.call('peer_reauthorize',role='owner',target_scope=sb2)
        self.emit('new-one',target=sb2)
        with self.assertRaises(Refused):self.read('new-one',scope=sb2,cap=self.b)
        self.assertEqual(self.read('new-one',scope=sb2,cap=fresh)['body'],'original work')
    def test_peer_page_scope_index_reorder_and_tamper(self):
        self.emit()
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("update peer_messages set recipient_scope=? where message_id='msg-request'",(json.dumps(dict(reversed(list(self.sb.items())))),))
        self.assertEqual(self.page()['items'][0]['body'],'original work')
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute("update peer_messages set recipient_scope=? where message_id='msg-request'",(json.dumps(self.sb|{'seat':'seat-phantom'}),))
        with self.assertRaises(Refused):self.page()

if __name__=='__main__':
    names=[(ReplyV2,n) for n in ('test_reordered_scope_valid_but_missing_event_never_hidden','test_bool_record_scope_denied','test_malformed_receipt_id_and_missing_new_request_event','test_current_epoch_needs_explicit_worker_cap_renewal')]+[(PeerV2,n) for n in ('test_reauthorized_pair_requires_new_cap_and_current_owner','test_peer_page_scope_index_reorder_and_tamper')]
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(klass(n) for klass,n in names))
    raise SystemExit(not result.wasSuccessful())
