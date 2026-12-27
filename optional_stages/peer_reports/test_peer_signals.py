"""Isolated peer + worker-signal acceptance. No real agent or credentials."""
import hashlib,json,pathlib,secrets,sqlite3,subprocess,sys,tempfile,unittest
from contextlib import closing
from direct_core import Refused
from host_cli import run,LocalPort

class PeerSignals(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(prefix='fixture-b-host-')
        self.addCleanup(self.t.cleanup)
        self.db=pathlib.Path(self.t.name)/'b-host.sqlite3'
        self.o,self.a,self.b,self.app=(secrets.token_hex(24) for i in range(4))
        self.sa={'project':'project-one','seat':'seat-A','generation':1,'epoch':0}
        self.sb=self.sa|{'seat':'seat-B'}
        self.call('init',owner=self.o,worker=self.a,approval_app=self.app)
        self.call('peer_setup',role='owner',target_scope=self.sb,target_worker_cap=self.b)
    def call(self,op,**kw):
        return run(self.db,{'op':op,'scope':self.sa,'cap':self.o,**kw})
    def emit(self,id='msg-request',kind='REQUEST',target=None,**kw):
        d={'role':'worker','scope':self.sa,'cap':self.a,'id':id,'kind':kind,'target':self.sb if target is None else target,
           'case_id':'case-one','step_id':'step-one','body':'original work'}
        return self.call('peer_emit',**(d|kw))
    def read(self,id='msg-request',**kw):
        return self.call('peer_read',**({'role':'worker','scope':self.sb,'cap':self.b,'id':id}|kw))
    def page(self,**kw):
        return self.call('peer_page',**({'role':'worker','scope':self.sb,'cap':self.b,'cursor':0}|kw))
    def receive(self,id='msg-request',**kw):
        return self.call('peer_receive',**({'role':'worker','scope':self.sb,'cap':self.b,'id':id}|kw))
    def reply(self,**kw):
        return self.emit('msg-reply','REPLY',self.sa,**({'scope':self.sb,'cap':self.b,'body':'independent result','correlation_id':'msg-request'}|kw))
    def digest(self):
        return hashlib.sha256(self.db.read_bytes()).hexdigest()
    def owner_page(self,**kw):
        return self.page(**({'role':'owner','scope':self.sa,'cap':self.o}|kw))
    def test_direct_request_receipt_reply_original(self):
        request=self.emit()
        x=self.read()
        self.assertEqual((x['body'],x['kind'],x['sender_scope'],x['recipient_scope']),('original work','REQUEST',self.sa,self.sb))
        self.assertIsNone(x['receipt'])
        with self.assertRaises(Refused):self.reply()
        receipt=self.receive()
        self.assertEqual(receipt['message_id'],'msg-request')
        reply=self.reply()
        got=self.read('msg-reply',scope=self.sa,cap=self.a)
        self.assertEqual((got['body'],got['correlation_id'],got['sender_scope']),('independent result','msg-request',self.sb))
        self.assertEqual(request['duplicate'],False);self.assertEqual(reply['duplicate'],False)
    def test_typed_worker_reports_and_human_response_not_approval(self):
        for kind,fields in [
            ('CONSULT',{'needed_decision':'Which source?'}),
            ('FAILURE',{'impact':'Step suspended','resume_condition':'New source','evidence_ref':'ref-1'}),
            ('APPROVAL_NEEDED',{'needed_decision':'May we publish?','impact':'Publish pending','resume_condition':'Explicit approval'}),
            ('PROGRESS',{'impact':'Research done','evidence_ref':'ref-2'})
        ]:
            self.emit('sig-'+kind.lower(),kind,'owner',**fields)
        p=self.owner_page()
        self.assertEqual([x['kind'] for x in p['items']],['CONSULT','FAILURE','APPROVAL_NEEDED','PROGRESS'])
        self.assertTrue(all(x['classification']=='WORKER_REPORT_UNVERIFIED' for x in p['items']))
        human=self.emit('owner-answer','HUMAN_RESPONSE',self.sa,role='owner',cap=self.o,
                        correlation_id='sig-approval_needed',body='I approve')
        m=self.read('owner-answer',scope=self.sa,cap=self.a)
        self.assertEqual(m['classification'],'HUMAN_RESPONSE_NOT_AUTHORIZATION')
        self.assertEqual(human['duplicate'],False)
        with closing(sqlite3.connect(self.db)) as c:
            self.assertEqual(c.execute('select count(*) from approval_waits').fetchone()[0],0)
            self.assertEqual(c.execute('select count(*) from records').fetchone()[0],0)
    def test_role_or_capability_cannot_forge_sender(self):
        for wrong in [{'role':'owner'},{'cap':self.o},{'cap':self.b},{'role':'worker','cap':self.app}]:
            with self.assertRaises(Refused):self.emit(**wrong)
        self.emit()
        with self.assertRaises(Refused):self.read(cap=self.a)
        with self.assertRaises(Refused):self.read(role='owner')
    def test_arbitrary_target_and_setup_denied(self):
        for target in [self.sb|{'project':'p-other'},self.sb|{'seat':'seat-unregistered'},self.sb|{'generation':2},self.sb|{'epoch':1},self.sa,'owner']:
            with self.assertRaises(Refused):self.emit(target=target)
        with self.assertRaises(Refused):self.call('peer_setup',role='owner',target_scope=self.sb|{'seat':'seat-C'},target_worker_cap=secrets.token_hex(24))
    def test_stop_old_worker_and_owner_history(self):
        self.emit()
        self.call('stop',scope=self.sb)
        sb1=self.sb|{'epoch':1}
        with self.assertRaises(Refused):self.read()
        with self.assertRaises(Refused):self.page(scope=sb1)
        with self.assertRaises(Refused):self.receive()
        with self.assertRaises(Refused):self.emit(id='msg-new')
        with self.assertRaises(Refused):self.owner_page(scope=self.sb)
        before=self.digest()
        p=self.owner_page(scope=sb1,result_scope=self.sb)
        self.assertEqual(p['items'][0]['body'],'original work')
        self.assertEqual(before,self.digest())
        self.call('resume',scope=sb1)
        with self.assertRaises(Refused):self.emit(id='msg-new',target=self.sb|{'epoch':2})
    def test_exact_duplicate_but_collision_and_duplicate_reply_denied(self):
        a=self.emit();b=self.emit()
        self.assertTrue(b['duplicate']);self.assertEqual(a['event_id'],b['event_id'])
        with self.assertRaises(Refused):self.emit(body='changed')
        a=self.receive();b=self.receive()
        self.assertTrue(b['duplicate']);self.assertEqual(a['receipt_id'],b['receipt_id'])
        self.reply();self.assertTrue(self.reply()['duplicate'])
        with self.assertRaises(Refused):self.emit('msg-another','REPLY',self.sa,scope=self.sb,cap=self.b,correlation_id='msg-request')
    def test_cursor_readonly_and_no_receipt(self):
        self.emit('msg-one');self.emit('msg-two')
        before=self.digest()
        p=self.page(limit=1);q=self.page(cursor=p['next_cursor'],limit=1)
        self.assertEqual([p['items'][0]['message_id'],q['items'][0]['message_id']],['msg-one','msg-two'])
        self.assertEqual(self.page(cursor=q['next_cursor'])['items'],[])
        self.assertEqual(p,self.page(limit=1))
        self.assertIsNone(p['items'][0]['receipt'])
        self.assertEqual(before,self.digest())
    def test_wrong_recipient_receipt_or_wrong_correlation(self):
        self.emit()
        with self.assertRaises(Refused):self.receive(scope=self.sa,cap=self.a)
        self.receive()
        with self.assertRaises(Refused):self.reply(correlation_id='unknown')
        with self.assertRaises(Refused):self.reply(step_id='step-different')
    def test_invalid_or_untrusted_metadata(self):
        for wrong in [{'auto_approve':True},{'kind':'UNEXPECTED'},{'kind':'APPROVAL_NEEDED','target':'owner'},{'kind':'FAILURE','target':'owner'},
                      {'body':'x'*4001},{'role':'worker','path':'arbitrary'},{'scope':self.sa|{'generation':2}}]:
            with self.assertRaises(Refused):self.emit(**wrong)
    def test_offline_restart_owner_read_worker_unavailable(self):
        self.emit()
        expected=self.owner_page()
        LocalPort(self.db).close_host(self.o)
        self.assertEqual(self.owner_page(),expected)
        with self.assertRaises(Refused):self.receive()
        with self.assertRaises(Refused):self.page()
        self.call('reconcile_restart')
        self.assertEqual(self.owner_page(),expected)
        self.assertEqual(self.read()['body'],'original work')
    def test_generation_rotation_denies_old_owner_and_worker(self):
        self.emit()
        # Fixture-only authority mutation to simulate generation reassignment.
        with closing(sqlite3.connect(self.db)) as c,c:
            c.execute('update authority set generation=2 where project=? and seat=?',(self.sb['project'],self.sb['seat']))
        with self.assertRaises(Refused):self.read()
        with self.assertRaises(Refused):self.owner_page(scope=self.sb|{'generation':2},result_scope=self.sb)
    def test_independent_subprocess_actor_roundtrip(self):
        def worker(op,scope,cap,**fields):
            d={'op':op,'scope':scope,'cap':cap,'role':'worker',**fields}
            p=subprocess.run([sys.executable,'-B',str(pathlib.Path(__file__).resolve().with_name('host_cli.py')),str(self.db)],
                             input=json.dumps(d),text=True,capture_output=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stdout)
            return json.loads(p.stdout)['result']
        worker('peer_emit',self.sa,self.a,id='actor-one',kind='REQUEST',target=self.sb,case_id='case-one',step_id='step-one',body='first task')
        req=worker('peer_read',self.sb,self.b,id='actor-one')
        self.assertEqual(req['body'],'first task')
        worker('peer_receive',self.sb,self.b,id='actor-one')
        worker('peer_emit',self.sb,self.b,id='actor-two',kind='REPLY',target=self.sa,case_id='case-one',step_id='step-one',body='second result',correlation_id='actor-one')
        result=worker('peer_read',self.sa,self.a,id='actor-two')
        self.assertEqual(result['body'],'second result')

    def test_human_response_does_not_open_existing_gate(self):
        self.call('approval_wait',gate_id='gate-one',request_id='request-gated',cause='OWNER_APPROVAL_REQUIRED',ttl=60)
        self.emit('sig-gated','APPROVAL_NEEDED','owner',needed_decision='Allow work?',impact='Hold gated operation',resume_condition='Actual approval')
        self.emit('answer-gated','HUMAN_RESPONSE',self.sa,role='owner',cap=self.o,correlation_id='sig-gated',body='yes')
        with self.assertRaises(Refused):
            self.call('guarded_send',gate_id='gate-one',id='request-gated',body='work')
        self.assertEqual(self.call('approval_status',gate_id='gate-one')['state'],'WAITING')
    def test_direct_review_return_and_handoff(self):
        self.emit('review-one','CONSULT',self.sb,needed_decision='Check draft',body='Review version 1')
        self.receive('review-one')
        self.emit('review-back','REPLY',self.sa,scope=self.sb,cap=self.b,correlation_id='review-one',body='Return for revision: source missing')
        self.assertEqual(self.read('review-back',scope=self.sa,cap=self.a)['body'],'Return for revision: source missing')
        self.receive('review-back',scope=self.sa,cap=self.a)
        self.emit('handoff-new','REQUEST',self.sb,correlation_id='review-back',body='Revised work with source; proceed')
        self.assertEqual(self.read('handoff-new')['correlation_id'],'review-back')
        self.receive('handoff-new')
        self.emit('handoff-reply','REPLY',self.sa,scope=self.sb,cap=self.b,correlation_id='handoff-new',body='Checked revised result')
    def test_independent_branch_keeps_communicating_after_worker_failure_report(self):
        self.emit('fail-D','FAILURE','owner',step_id='step-D',impact='D held',resume_condition='Source required',evidence_ref='source-missing')
        self.emit('work-E','REQUEST',self.sb,step_id='step-E',body='Independent work E')
        self.receive('work-E')
        self.emit('done-E','REPLY',self.sa,scope=self.sb,cap=self.b,step_id='step-E',correlation_id='work-E',body='E completed')
        items=self.owner_page()['items']
        self.assertEqual([(x['step_id'],x['kind']) for x in items],[('step-D','FAILURE'),('step-E','REQUEST'),('step-E','REPLY')])
        # External harness decides that D's missing required result holds Z; B does not decide DAG or quality.
        self.assertFalse(any(x['step_id']=='step-D' and x['kind']=='REPLY' for x in items))

if __name__=='__main__':
    unittest.main(verbosity=2)
