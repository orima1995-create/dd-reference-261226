"""Fixture B-only canonical result read contract; no A dependencies or live auth.

An operator opens the local host; the request supplies no path/database/credential
configuration. The exact currently registered project/seat/generation/epoch and
role capability authorize the read. An authenticated owner can explicitly read
an earlier epoch in that same generation; workers only their live current epoch.
No mutations, receipt claiming, approvals, wake or externally supplied DB.
"""
import hashlib
import hmac
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from dataclasses import asdict
from direct_core import Scope, Refused, ident, hint, body_digest

MAX_CURSOR=2**63-1
_ALLOWED={
    'host_identity':{'singleton','marker'},
    'host':{'singleton','owner_hash','clock'},
    'authority':{'project','seat','generation','epoch','worker_hash','stopped'},
    'host_lifecycle':{'online'},
    'reader_binding':{'project','seat','generation','epoch','cap_hash'},
    'records':{'id','record'},
    'receipts':{'id','event_id','payload','scope','committed_at'},
    'events':{'seq','event_id','kind','direction','request_id','scope'},
}

def need(ok):
    if not ok:
        raise Refused('canonical reply unavailable or scope denied')

def canon(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'))

def checked_scope(raw):
    need(type(raw) is dict)
    try:
        return Scope(**raw)
    except (TypeError,ValueError) as e:
        raise Refused('invalid stored scope') from e

def install_reader_registry(c):
    # Only LocalPort.create on a new fixture can create these tables.
    c.execute('CREATE TABLE managed_epoch_seats(project TEXT,seat TEXT,PRIMARY KEY(project,seat))')
    c.execute('CREATE TABLE reader_binding(project TEXT,seat TEXT,generation INTEGER,epoch INTEGER,cap_hash TEXT UNIQUE,PRIMARY KEY(project,seat,generation,epoch))')

def require_reader_registry(c):
    need({r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name IN ('managed_epoch_seats','reader_binding')")}=={'managed_epoch_seats','reader_binding'})

def register_reader(c,s,h):
    require_reader_registry(c)
    c.execute('INSERT INTO reader_binding VALUES(?,?,?,?,?)',(s.project,s.seat,s.generation,s.epoch,h))

def mark_managed(c,s):
    require_reader_registry(c)
    c.execute('INSERT OR IGNORE INTO managed_epoch_seats VALUES(?,?)',(s.project,s.seat))

def require_managed_worker(c,s,h):
    require_reader_registry(c)
    if c.execute('SELECT 1 FROM managed_epoch_seats WHERE project=? AND seat=?',(s.project,s.seat)).fetchone():
        need(binding_matches(c,s,h))

def binding_matches(c,s,h):
    return c.execute('SELECT cap_hash FROM reader_binding WHERE project=? AND seat=? AND generation=? AND epoch=?',(s.project,s.seat,s.generation,s.epoch)).fetchone()==(h,)

def renew_reader(port,d,s):
    need(set(d)=={'op','scope','cap','role','new_worker_cap'} and d['role']=='owner')
    h=cap_digest(d['new_worker_cap'])
    with port.tx() as (c,_):
        port.authority(c,d['cap'],'send',s)
        require_reader_registry(c)
        need(exactly_one(c,'SELECT online FROM host_lifecycle')==(1,))
        old=exactly_one(c,'SELECT worker_hash FROM authority WHERE project=? AND seat=?',(s.project,s.seat))[0]
        owner=exactly_one(c,'SELECT owner_hash FROM host WHERE singleton=1')[0]
        app=exactly_one(c,'SELECT cap_hash FROM approval_source')[0]
        need(h not in (old,owner,app) and not c.execute('SELECT 1 FROM authority WHERE worker_hash=?',(h,)).fetchone())
        need(c.execute('SELECT 1 FROM reader_binding WHERE project=? AND seat=?',(s.project,s.seat)).fetchone() is not None)
        need(not c.execute('SELECT 1 FROM reader_binding WHERE project=? AND seat=? AND generation=? AND epoch=?',(s.project,s.seat,s.generation,s.epoch)).fetchone())
        need(not c.execute('SELECT 1 FROM reader_binding WHERE cap_hash=?',(h,)).fetchone())
        for (raw,) in c.execute('SELECT record FROM records'):
            r=json.loads(raw)
            if checked_scope(r['scope'])==s:
                need(r['state']!='ACTIVE')
        register_reader(c,s,h)
        need(c.execute('UPDATE authority SET worker_hash=? WHERE project=? AND seat=? AND generation=? AND epoch=?',(h,s.project,s.seat,s.generation,s.epoch)).rowcount==1)
        return {'state':'RENEWED','scope':asdict(s),'legacy_worker_rotated':True}

def cap_digest(cap):
    need(type(cap) is str and len(cap)>=32)
    return hashlib.sha256(cap.encode()).hexdigest()

def exactly_one(c,sql,params=()):
    rows=c.execute(sql,params).fetchall()
    need(len(rows)==1)
    return rows[0]

@contextmanager
def read_only(port):
    marker=port.marker()
    c=sqlite3.connect(port.path.as_uri()+'?mode=ro',uri=True,timeout=3)
    try:
        c.execute('PRAGMA query_only=ON')
        def allowed(action,table,column,db,trigger):
            if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_TRANSACTION):
                return sqlite3.SQLITE_OK if trigger is None else sqlite3.SQLITE_DENY
            if action==sqlite3.SQLITE_READ and db=='main' and trigger is None and table in _ALLOWED and column in _ALLOWED[table]:
                return sqlite3.SQLITE_OK
            if action==sqlite3.SQLITE_FUNCTION and column in ('json_extract','count') and trigger is None:
                return sqlite3.SQLITE_OK
            return sqlite3.SQLITE_DENY
        c.set_authorizer(allowed)
        c.execute('BEGIN')
        need(json.loads(exactly_one(c,'SELECT marker FROM host_identity WHERE singleton=1')[0])==marker)
        yield c
        need(port.marker()==marker)
    except (sqlite3.Error,OSError,KeyError,TypeError,ValueError) as exc:
        if isinstance(exc,Refused):
            raise
        raise Refused('canonical reply unavailable or scope denied') from exc
    finally:
        c.close()

def authorize(c,cap,role,current,target):
    owner,clock=exactly_one(c,'SELECT owner_hash,clock FROM host WHERE singleton=1')
    need(type(clock) is int and int(time.time())>=clock)
    gen,ep,worker,stop=exactly_one(c,'SELECT generation,epoch,worker_hash,stopped FROM authority WHERE project=? AND seat=?',(current.project,current.seat))
    need((current.generation,current.epoch)==(gen,ep) and stop in (0,1))
    need((target.project,target.seat,target.generation)==(current.project,current.seat,current.generation) and target.epoch<=current.epoch)
    # Distinct capabilities; the caller can't switch roles by relabeling a token.
    need(type(owner) is str and type(worker) is str and owner!=worker)
    h=cap_digest(cap)
    if role=='owner':
        need(hmac.compare_digest(owner,h))
    elif role=='worker':
        need(hmac.compare_digest(worker,h) and binding_matches(c,current,h) and target==current and stop==0 and exactly_one(c,'SELECT online FROM host_lifecycle')==(1,))
    else:
        raise Refused('role denied')

def correlated_result(c,s,rid):
    scope=asdict(s)
    r=json.loads(exactly_one(c,'SELECT record FROM records WHERE id=?',(ident(rid),))[0])
    need(checked_scope(r['scope'])==s and r['state']=='REPLIED' and r['delivery']=='SAVED' and type(r['attempt']) is int and r['attempt']==1)
    need(body_digest(r['body'])==r['body_digest'])
    rep=r['reply']
    need(type(rep) is dict and set(rep)=={'id','digest','body','attempt'} and rep['attempt']==r['attempt'] and type(rep['attempt']) is int)
    need(body_digest(rep['body'])==rep['digest'])
    ident(rep['id'])
    receipt_eid,payload,receipt_scope,received=exactly_one(c,'SELECT event_id,payload,scope,committed_at FROM receipts WHERE id=?',(rid,))
    need(type(receipt_eid) is str and bool(re.fullmatch('[0-9a-f]{32}',receipt_eid)) and json.loads(payload)==hint(rid) and checked_scope(json.loads(receipt_scope))==s)
    nc,ne,ns=exactly_one(c,"SELECT seq,event_id,scope FROM events WHERE request_id=? AND kind='NEW_REQUEST' AND direction='seat'",(rid,))
    need(checked_scope(json.loads(ns))==s and ne==hashlib.sha256(canon(['NEW_REQUEST','seat',rid,scope]).encode()).hexdigest())
    need(all(type(x) is int for x in (received,r['claimed'],r['lease_until'],r['expires'])) and received<=r['claimed']<r['lease_until']<=r['expires'])
    cursor,eid,event_scope=exactly_one(c,"SELECT seq,event_id,scope FROM events WHERE request_id=? AND kind='REPLY_COMMITTED' AND direction='owner'",(rid,))
    need(type(nc) is int and type(cursor) is int and 0<nc<cursor and checked_scope(json.loads(event_scope))==s and eid==hashlib.sha256(canon(['REPLY_COMMITTED','owner',rid,scope]).encode()).hexdigest())
    return {'state':'REPLIED','scope':scope,'request_id':rid,'reply_id':rep['id'],'attempt':rep['attempt'],'body':rep['body'],'digest':rep['digest'],'cursor':cursor,'event_id':eid}

def read_reply_operation(port,d,current):
    op=d['op']
    # No paths, role escalation, or arbitrary SQL through this command interface.
    common={'op','scope','cap','role','result_scope'}
    allowed=common|({'id'} if op=='reply_read' else {'cursor','limit'})
    need(set(d)<=allowed and {'op','scope','cap','role'}<=set(d))
    target=Scope(**d['result_scope']) if 'result_scope' in d else current
    with read_only(port) as c:
        authorize(c,d['cap'],d['role'],current,target)
        if op=='reply_read':
            return correlated_result(c,target,d['id'])
        need(op=='reply_page')
        cursor,limit=d.get('cursor',0),d.get('limit',100)
        need(type(cursor) is int and 0<=cursor<=MAX_CURSOR and type(limit) is int and 1<=limit<=100)
        # Select on semantic fields, validate types, then compare actual ID sets.
        # Do not use serialized object key order or only count() to infer absence.
        expected=set()
        for rid,raw in c.execute("SELECT id,record FROM records WHERE json_extract(record,'$.scope.project')=? AND json_extract(record,'$.scope.seat')=?",(target.project,target.seat)):
            r=json.loads(raw);stored=checked_scope(r['scope'])
            if stored==target and r['state']=='REPLIED':
                expected.add(ident(rid))
        matching=[]
        for seq,rid,raw in c.execute("SELECT seq,request_id,scope FROM events WHERE kind='REPLY_COMMITTED' AND direction='owner' AND json_extract(scope,'$.project')=? AND json_extract(scope,'$.seat')=? ORDER BY seq",(target.project,target.seat)):
            if checked_scope(json.loads(raw))==target:
                matching.append((seq,ident(rid)))
        need(len(matching)==len(expected) and {rid for _,rid in matching}==expected)
        items=[]
        for seq,rid in matching:
            got=correlated_result(c,target,rid)
            need(got['cursor']==seq)
            if seq>cursor and len(items)<limit:
                items.append(got)
        return {'items':items,'next_cursor':items[-1]['cursor'] if items else cursor}
