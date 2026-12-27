"""Rehearse the independent signal view against the frozen public synthetic fixture.
The fixture_source directory must be a verified local copy of the published stage.
No actual service, account or production store is involved.
"""
import hashlib,json,pathlib,subprocess,sys
ROOT=pathlib.Path(__file__).resolve().parent
FIXTURE=ROOT/'fixture_source'
SOURCE_SHA={
 'direct_core.py':'ef4ee8f0d3a4cf2523029416b55c78987a45ff565b37458e02d78316ad18121d',
 'host_cli.py':'1b7e781b087a1782a5c12066b97219e7545f02ede2f519b01c5443490f582410',
 'peer_signals.py':'c08ef6fbfa5ab4e62e77846e1938b430d21df3a2cb3c05993295adce62b07040',
 'canonical_reply.py':'fd7128fe64ec6df0c2740a3854765aaa4148070179043902a8065b77f424d9ca',
 'test_peer_signals.py':'f5f7aee57d45cc81440a82ef9b2c73596f47c466d3b935b2a08f1e743efb46c3',
}

def main():
    for name,expected in SOURCE_SHA.items():
        p=FIXTURE/name
        if p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise SystemExit('fixture source mismatch')
    sys.path.insert(0,str(FIXTURE))
    from test_peer_signals import PeerSignals
    case=PeerSignals('test_direct_request_receipt_reply_original')
    case.setUp()
    marker='SYNTHETIC_BODY_KEEP_LOCAL'
    def captured(op,**args):
        # This is the existing local fixture CLI. The view never receives these inputs.
        payload={'op':op,'scope':case.sa,'cap':case.o,**args}
        p=subprocess.run([sys.executable,'-B',str(FIXTURE/'host_cli.py'),str(case.db)],input=json.dumps(payload),capture_output=True,text=True,timeout=10)
        if p.returncode!=0:raise AssertionError('fixture output unavailable')
        return {'source':op,'output':json.loads(p.stdout)}
    try:
        case.emit(body=marker);case.receive();case.reply(body=marker)
        case.emit('signal-consult','CONSULT','owner',body=marker,needed_decision=marker)
        case.emit('signal-failure','FAILURE','owner',body=marker,impact=marker,evidence_ref='synthetic-source',resume_condition='new source')
        case.emit('signal-approval','APPROVAL_NEEDED','owner',body=marker,needed_decision=marker,impact='pending',resume_condition='explicit approval')
        case.emit('signal-progress','PROGRESS','owner',body=marker,impact='reported progress',evidence_ref='synthetic-source')
        case.call('send',id='canonical-one',body=marker)
        case.call('claim',cap=case.a,id='canonical-one',hint={'request_id':'canonical-one'})
        case.call('reply',cap=case.a,id='canonical-one',reply_id='reply-canonical',attempt=1,body=marker)
        case.call('approval_wait',gate_id='gate-one',request_id='future-work',cause='OWNER_APPROVAL_REQUIRED',ttl=60)
        peer=captured('peer_page',role='owner',cursor=0)
        reply=captured('reply_page',role='owner',cursor=0)
        case.call('send',id='active-one',body=marker)
        case.call('claim',cap=case.a,id='active-one',hint={'request_id':'active-one'})
        case.call('stop')
        event=captured('events',scope=case.sa|{'epoch':1},direction='owner',cursor=0)
        feeds={'feeds':[peer,reply,event,peer]}
        p=subprocess.run([sys.executable,'-B',str(ROOT/'signal_view.py')],input=json.dumps(feeds),capture_output=True,text=True,timeout=10)
        observed=json.loads(p.stdout)
        kinds={s['kind'] for s in observed['signals']}
        required={'REQUEST','REPLY','RECEIPT_RECORDED','CONSULT','FAILURE','APPROVAL_NEEDED','PROGRESS','CANONICAL_REPLY_SAVED','REPLY_COMMITTED','APPROVAL_REQUIRED','WORK_UNKNOWN'}
        assert p.returncode==0 and observed['view_only'] and observed['status']=='OBSERVED'
        assert required<=kinds
        assert any(s['occurrence']=='DUPLICATE' and s['kind']=='FAILURE' for s in observed['signals'])
        assert not any(v in p.stdout for v in (marker,case.o,case.a,case.b,case.app))
        print(json.dumps({'fixture_source_files':len(SOURCE_SHA),'feeds':len(observed['feeds']),
                          'signals':len(observed['signals']),'kinds':sorted(kinds),
                          'duplicates':sum(s['occurrence']=='DUPLICATE' for s in observed['signals']),
                          'content_or_cap_output':False,'live_connections':0,'view_only':True},ensure_ascii=True))
    finally:
        case.doCleanups()
if __name__=='__main__':main()
