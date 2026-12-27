"""Independent managed registry counterexamples, isolated fixture only."""
import unittest,sqlite3,tempfile,pathlib,secrets,hashlib
from contextlib import closing
from direct_core import Refused
from host_cli import run
from test_managed_epoch_v3 import ManagedEpoch

class ManagedV4(ManagedEpoch):
    def test_owner_cannot_renew_missing_management_registry(self):
        self.call('stop');self.call('resume',scope=self.s|{'epoch':1});self.s=self.s|{'epoch':2}
        with closing(sqlite3.connect(self.db)) as c,c:c.execute('DROP TABLE managed_epoch_seats')
        before=hashlib.sha256(self.db.read_bytes()).hexdigest()
        with self.assertRaises(Refused):self.call('reader_renew',role='owner',new_worker_cap=secrets.token_hex(24))
        self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).hexdigest())
    def test_managed_same_owner_worker_refused_before_creation(self):
        with tempfile.TemporaryDirectory(prefix='fixture-b-host-') as d:
            db=pathlib.Path(d)/'b-host.sqlite3'
            with self.assertRaises(Refused):
                run(db,{'op':'init','scope':self.s,'owner':self.o,'worker':self.o,'managed_epoch':True})
            self.assertFalse(db.exists())
    def test_peer_setup_cannot_recreate_missing_management_registry(self):
        with closing(sqlite3.connect(self.db)) as c,c:c.execute('DROP TABLE managed_epoch_seats')
        before=hashlib.sha256(self.db.read_bytes()).hexdigest()
        with self.assertRaises(Refused):
            self.call('peer_setup',role='owner',target_scope=self.s|{'seat':'other-seat'},target_worker_cap=secrets.token_hex(24))
        self.assertEqual(before,hashlib.sha256(self.db.read_bytes()).hexdigest())

if __name__=='__main__':
    names=['test_owner_cannot_renew_missing_management_registry','test_managed_same_owner_worker_refused_before_creation','test_peer_setup_cannot_recreate_missing_management_registry']
    r=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(ManagedV4(n) for n in names));raise SystemExit(not r.wasSuccessful())
