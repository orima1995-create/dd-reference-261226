"""Synthetic and pure-adapter tests. No actual service, credentials or data."""
import json,subprocess,sys,pathlib,unittest

class SignalView(unittest.TestCase):
    def setUp(self):
        self.mod=__import__('signal_view')
    def batch(self,*feeds):
        return self.mod.project_signals({'feeds':list(feeds)})
    def feed(self,source,result):
        return {'source':source,'output':{'ok':True,'result':result}}
    def peer(self,kind,num,receipt=None,classification='WORKER_REPORT_UNVERIFIED'):
        return {'kind':kind,'event_id':f'{num:064x}','cursor':num,
                'classification':classification,'receipt':receipt,'body':'DO_NOT_EMIT',
                'metadata':{'needed_decision':'DO_NOT_EMIT'},'message_id':'DO_NOT_EMIT'}
    def test_typed_worker_reports_survive_without_content(self):
        rows=[self.peer(k,i) for i,k in enumerate(('CONSULT','FAILURE','APPROVAL_NEEDED','PROGRESS'),1)]
        got=self.batch(self.feed('peer_page',{'items':rows,'next_cursor':4}))
        self.assertEqual([s['kind'] for s in got['signals']],['CONSULT','FAILURE','APPROVAL_NEEDED','PROGRESS'])
        self.assertEqual(got['feeds'][0]['next_cursor'],4)
        self.assertEqual(got['status'],'OBSERVED')
        serialized=json.dumps(got)
        self.assertNotIn('DO_NOT_EMIT',serialized)
        self.assertNotIn('body',serialized)
    def test_saved_and_receipt_distinct_and_no_approval_from_human(self):
        receipt={'receipt_id':'7'*64,'received_utc':10}
        rows=[self.peer('REQUEST',1,receipt,'PEER_WORK_MESSAGE'),
              self.peer('HUMAN_RESPONSE',2,None,'HUMAN_RESPONSE_NOT_AUTHORIZATION')]
        got=self.batch(self.feed('peer_page',{'items':rows,'next_cursor':2}),
                       self.feed('reply_page',{'items':[{'state':'REPLIED','event_id':'a'*64,'cursor':1,'body':'DO_NOT_EMIT'}],'next_cursor':1}))
        self.assertEqual([(x['kind'],x['state']) for x in got['signals']],
                         [('REQUEST','RECORDED'),('RECEIPT_RECORDED','EXPLICIT_RECEIPT'),('HUMAN_RESPONSE','NOT_AUTHORIZATION'),('CANONICAL_REPLY_SAVED','SAVED_NOT_ACCEPTED')])
    def test_repeat_and_collision_remain_visible(self):
        row=self.peer('FAILURE',1)
        a=self.feed('peer_page',{'items':[row],'next_cursor':1})
        b=self.feed('peer_page',{'items':[row|{'kind':'PROGRESS'}],'next_cursor':1})
        got=self.batch(a,a,b)
        self.assertEqual([x['occurrence'] for x in got['signals']],['NEW','DUPLICATE','CONFLICT'])
        self.assertEqual(got['status'],'INCOMPLETE')
        self.assertEqual(got['signals'][0]['signal_id'],got['signals'][1]['signal_id'])
        self.assertEqual(got['signals'][1]['signal_id'],got['signals'][2]['signal_id'])
    def test_unknown_and_refused_not_silent_empty(self):
        a=self.feed('peer_page',{'items':[],'next_cursor':0})
        b={'source':'reply_page','output':{'ok':False,'status':'REFUSED_OR_HOLD','untrusted':'DO_NOT_EMIT'}}
        c=self.feed('peer_page',{'items':[self.peer('UNRECOGNIZED',1)],'next_cursor':1})
        got=self.batch(a,b,c)
        self.assertEqual([x['state'] for x in got['feeds']],['EMPTY','HOLD','INCOMPLETE'])
        self.assertEqual(got['status'],'INCOMPLETE')
        self.assertEqual([x['kind'] for x in got['signals']],['UNKNOWN_SIGNAL','UNKNOWN_SIGNAL'])
        self.assertNotIn('DO_NOT_EMIT',json.dumps(got))
    def test_legacy_events_and_approval_are_distinct(self):
        kinds=['NEW_REQUEST','REPLY_COMMITTED','DELIVERY_UNKNOWN','WORK_UNKNOWN','APPROVAL_REQUIRED','APPROVAL_CONFIRMED','APPROVAL_DENIED']
        items=[{'kind':k,'event_id':f'{i:064x}','cursor':i,'cause':'DO_NOT_EMIT'} for i,k in enumerate(kinds,1)]
        got=self.batch(self.feed('events',{'events':items}))
        states=[s['state'] for s in got['signals']]
        self.assertEqual(states,['ID_NOTICE_ONLY','SAVED_EVENT_ONLY','DELIVERY_UNKNOWN','WORK_UNKNOWN','GATE_WAITING','GATE_CONFIRMED_NOT_EXECUTION','GATE_DENIED'])
        self.assertEqual(got['status'],'OBSERVED')
    def test_missing_fields_and_bad_cursor_not_reported_as_complete(self):
        got=self.batch(self.feed('peer_page',{'items':[{'kind':'FAILURE'}],'next_cursor':0}))
        self.assertEqual(got['status'],'INCOMPLETE')
        self.assertEqual(got['signals'][0]['kind'],'UNKNOWN_SIGNAL')
        self.assertEqual(got['signals'][0]['observed_kind'],'FAILURE')
        got=self.batch(self.feed('peer_page',{'items':[self.peer('FAILURE',3)],'next_cursor':1}))
        self.assertEqual(got['status'],'INCOMPLETE')
        self.assertTrue(any(x['kind']=='FAILURE' for x in got['signals']))
    def test_independent_json_stdio_no_dd_dependency(self):
        root=pathlib.Path(__file__).resolve().parent
        p=subprocess.run([sys.executable,'-B',str(root/'signal_view.py')],cwd=root,
                         input=json.dumps({'feeds':[self.feed('peer_page',{'items':[self.peer('APPROVAL_NEEDED',1)],'next_cursor':1})]}),
                         capture_output=True,text=True,timeout=5)
        self.assertEqual(p.returncode,0,p.stderr)
        got=json.loads(p.stdout);self.assertEqual(got['signals'][0]['state'],'REQUEST_NOT_AUTHORIZATION')
        self.assertNotIn('DO_NOT_EMIT',p.stdout)
    def test_invalid_top_level_rejected_without_echo(self):
        got=self.mod.project_signals({'data':'DO_NOT_EMIT'})
        self.assertEqual(got['status'],'INCOMPLETE')
        self.assertNotIn('DO_NOT_EMIT',json.dumps(got))

if __name__=='__main__':
    unittest.main(verbosity=2)
