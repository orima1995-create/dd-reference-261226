"""Offline signal projection for already obtained local fixture results.
No DD import, database access, subprocess, network, credential handling, or action.
The consumer provides the result envelopes; this view does not authenticate them.
"""
import hashlib,json,re,sys

SOURCES={'events','peer_page','peer_read','reply_page','reply_read','peer_receive'}
MAX_FEEDS=32
MAX_RECORDS=512
MAX_BYTES=2_000_000
MAX_CURSOR=2**63-1
PEER={
 'REQUEST':('PEER_WORK_MESSAGE','RECORDED'),
 'REPLY':('PEER_WORK_MESSAGE','PEER_REPLY_RECORDED'),
 'CONSULT':('WORKER_REPORT_UNVERIFIED','CONSULT_REPORTED'),
 'FAILURE':('WORKER_REPORT_UNVERIFIED','FAILURE_REPORTED'),
 'APPROVAL_NEEDED':('WORKER_REPORT_UNVERIFIED','REQUEST_NOT_AUTHORIZATION'),
 'PROGRESS':('WORKER_REPORT_UNVERIFIED','PROGRESS_REPORTED'),
 'HUMAN_RESPONSE':('HUMAN_RESPONSE_NOT_AUTHORIZATION','NOT_AUTHORIZATION'),
}
EVENT={
 'NEW_REQUEST':'ID_NOTICE_ONLY','NEXT_READY':'ID_NOTICE_ONLY','SEAT_RESUMED':'LOGICAL_RESUME_ONLY',
 'REPLY_COMMITTED':'SAVED_EVENT_ONLY','DELIVERY_UNKNOWN':'DELIVERY_UNKNOWN','WORK_UNKNOWN':'WORK_UNKNOWN',
 'APPROVAL_REQUIRED':'GATE_WAITING','APPROVAL_CONFIRMED':'GATE_CONFIRMED_NOT_EXECUTION','APPROVAL_DENIED':'GATE_DENIED',
}

def bounded_int(x):
    return type(x) is int and 0<=x<=MAX_CURSOR

def is_id(x):
    return type(x) is str and re.fullmatch('[0-9a-f]{64}',x) is not None

def alias(namespace,value):
    if not is_id(value):return None
    return 'sig-'+hashlib.sha256(('dd-view-v1:'+namespace+':'+value).encode()).hexdigest()[:32]

def make_signal(kind,state,signal_id=None,cursor=None,related=None):
    out={'kind':kind,'state':state,'signal_id':signal_id,'cursor':cursor}
    if related:out['related_signal_id']=related
    return out

def project_signals(batch):
    rows=[];feed_results=[];seen={};incomplete=False
    def unknown(state='INCOMPLETE_RECORD',cursor=None,observed_kind=None):
        nonlocal incomplete
        incomplete=True
        record={**make_signal('UNKNOWN_SIGNAL',state,cursor=cursor),'occurrence':'UNKNOWN'}
        # Preserve a recognized reported category even when its evidence is incomplete.
        if type(observed_kind) is str and observed_kind in PEER.keys()|EVENT.keys():
            record['observed_kind']=observed_kind
        rows.append(record)
    def add(s,declared_duplicate=False):
        nonlocal incomplete
        key=s['signal_id']
        if key is None:
            unknown(cursor=s['cursor']);return
        signature=(s['kind'],s['state'],s.get('related_signal_id'))
        # Receipt can be observed directly before its associated page. Missing correlation
        # is not a contradiction; kind/state mismatch or two differing known links is.
        previous=seen.get(key)
        if previous is None:
            occurrence='DUPLICATE' if declared_duplicate else 'NEW'
            seen[key]=signature
        elif previous[:2]!=signature[:2] or previous[2] and signature[2] and previous[2]!=signature[2]:
            occurrence='CONFLICT';incomplete=True
        else:
            occurrence='DUPLICATE'
            seen[key]=(signature[0],signature[1],previous[2] or signature[2])
        rows.append({**s,'occurrence':occurrence})
    if type(batch) is not dict or set(batch)!={'feeds'} or type(batch['feeds']) is not list or len(batch['feeds'])>MAX_FEEDS:
        unknown('INVALID_BATCH')
    else:
        total=0
        for envelope in batch['feeds']:
            source=envelope.get('source') if type(envelope) is dict else None
            source=source if type(source) is str and source in SOURCES else 'unknown'
            feed={'source':source,'state':'OBSERVED','next_cursor':None}
            feed_results.append(feed)
            prior=incomplete;incomplete=False
            if type(envelope) is not dict or set(envelope)!={'source','output'} or source=='unknown':
                unknown('INVALID_FEED')
            else:
                payload=envelope['output']
                if type(payload) is not dict or type(payload.get('ok')) is not bool:
                    unknown('INVALID_OUTPUT')
                elif not payload['ok']:
                    # Don't echo external error text or interpret refusal as absence.
                    unknown('SOURCE_REFUSED_OR_HOLD');feed['state']='HOLD'
                elif type(payload.get('result')) is not dict:
                    unknown('INVALID_OUTPUT')
                else:
                    result=payload['result']
                    if source in ('peer_page','reply_page'):
                        items=result.get('items');nc=result.get('next_cursor')
                        if not bounded_int(nc):unknown('INVALID_CURSOR')
                        else:feed['next_cursor']=nc
                    elif source=='events':
                        items=result.get('events')
                    else:items=[result]
                    if type(items) is not list or total+len(items)>MAX_RECORDS:
                        unknown('RECORD_LIMIT_OR_MISSING')
                    else:
                        total+=len(items);last=None
                        if not items:feed['state']='EMPTY'
                        for item in items:
                            if type(item) is not dict:
                                unknown();continue
                            if source=='peer_receive':
                                sid=alias('receipt',item.get('receipt_id'))
                                if sid is None or type(item.get('duplicate')) is not bool:unknown();continue
                                add(make_signal('RECEIPT_RECORDED','EXPLICIT_RECEIPT',sid),item['duplicate']);continue
                            cursor=item.get('cursor')
                            if not bounded_int(cursor):unknown('INVALID_CURSOR',observed_kind=item.get('kind'));continue
                            if last is not None and cursor<=last:unknown('NON_INCREASING_CURSOR',cursor)
                            last=cursor
                            if feed['next_cursor'] is not None and cursor>feed['next_cursor']:
                                unknown('CURSOR_INCOMPLETE',cursor)
                            if source.startswith('peer_'):
                                key=alias('peer',item.get('event_id'));kind=item.get('kind')
                                if type(kind) is not str or kind not in PEER or item.get('classification')!=PEER[kind][0] or key is None:
                                    unknown('UNRECOGNIZED_PEER_SIGNAL',cursor,kind);continue
                                add(make_signal(kind,PEER[kind][1],key,cursor))
                                if 'receipt' not in item:unknown('RECEIPT_STATE_MISSING',cursor)
                                elif item['receipt'] is not None:
                                    receipt=item['receipt']
                                    rid=alias('receipt',receipt.get('receipt_id')) if type(receipt) is dict else None
                                    if rid is None:unknown('RECEIPT_STATE_UNKNOWN',cursor)
                                    else:add(make_signal('RECEIPT_RECORDED','EXPLICIT_RECEIPT',rid,cursor,key))
                            elif source.startswith('reply_'):
                                key=alias('canonical',item.get('event_id'))
                                if key is None or item.get('state')!='REPLIED':unknown('REPLY_STATE_UNKNOWN',cursor);continue
                                add(make_signal('CANONICAL_REPLY_SAVED','SAVED_NOT_ACCEPTED',key,cursor))
                            else:
                                key=alias('event',item.get('event_id'));kind=item.get('kind')
                                if key is None or type(kind) is not str or kind not in EVENT:
                                    unknown('UNRECOGNIZED_EVENT',cursor,kind);continue
                                add(make_signal(kind,EVENT[kind],key,cursor))
            if incomplete and feed['state']!='HOLD':feed['state']='INCOMPLETE'
            incomplete=prior or incomplete
    return {'schema':'direct-signal-view-v1','view_only':True,'status':'INCOMPLETE' if incomplete else 'OBSERVED' if rows else 'NO_SIGNALS',
            'signals':rows,'feeds':feed_results}

def main():
    try:
        raw=sys.stdin.buffer.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:raise ValueError('input limit')
        result=project_signals(json.loads(raw))
    except (ValueError,UnicodeError,TypeError,RecursionError):
        result=project_signals(None)
    print(json.dumps(result,separators=(',',':'),ensure_ascii=True))

if __name__=='__main__':
    main()
