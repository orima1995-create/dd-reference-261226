"""Isolated B-only peer and worker report contract. No A imports / native wake.

Only a trusted, current owner may initially enroll a second distinct fixture
actor and explicitly permit a bidirectional pair. After that, each sender and
recipient uses its own current capability. Reports are claims, not decisions.
Read/page is a read-only view; explicit receive is separately recorded.
"""
import hashlib,json,sqlite3
from contextlib import contextmanager
from dataclasses import asdict
from direct_core import Scope,Refused,ident,body_digest
from canonical_reply import authorize,canon,cap_digest,exactly_one,MAX_CURSOR,register_reader,binding_matches,mark_managed,require_reader_registry

REPORTS={'CONSULT','FAILURE','APPROVAL_NEEDED','PROGRESS'}
META={'evidence_ref','impact','resume_condition','needed_decision'}
COMMON={'op','scope','cap','role'}
FIELDS={'message_id','sender_scope','recipient_scope','sender_role','recipient_role','kind','case_id','step_id','body','body_digest','correlation_id','metadata','classification','created_utc'}
READ_COLUMNS={
 'host_identity':{'singleton','marker'},'host':{'singleton','owner_hash','clock'},
 'authority':{'project','seat','generation','epoch','worker_hash','stopped'},
 'host_lifecycle':{'online'},
 'reader_binding':{'project','seat','generation','epoch','cap_hash'},
 'peer_messages':{'seq','message_id','event_id','sender_scope','recipient_scope','kind','correlation_id','record'},
 'peer_receipts':{'message_id','receipt_id','recipient_scope','received_utc'},
}

def require(x):
 if not x:raise Refused('peer request unavailable or scope denied')

def sha(x):return hashlib.sha256(canon(x).encode()).hexdigest()

def scope_of(x):
 require(type(x) is dict)
 try:return Scope(**x)
 except (TypeError,ValueError) as exc:raise Refused('peer scope') from exc

def online(c):
 require(exactly_one(c,'SELECT online FROM host_lifecycle')==(1,))

def current(c,s):
 require(exactly_one(c,'SELECT generation,epoch,stopped FROM authority WHERE project=? AND seat=?',(s.project,s.seat))==(s.generation,s.epoch,0))

def assert_pair(c,a,b):
 require(a.project==b.project and a.seat!=b.seat)
 current(c,b)
 require(c.execute('SELECT 1 FROM peer_acl WHERE sender_scope=? AND recipient_scope=?',(canon(asdict(a)),canon(asdict(b)))).fetchone()==(1,))

@contextmanager
def readonly(port):
 marker=port.marker()
 c=sqlite3.connect(port.path.as_uri()+'?mode=ro',uri=True,timeout=3)
 try:
  c.execute('PRAGMA query_only=ON')
  def guard(action,table,col,db,trigger):
   if trigger is not None:return sqlite3.SQLITE_DENY
   if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_TRANSACTION):return sqlite3.SQLITE_OK
   if action==sqlite3.SQLITE_READ and db=='main' and table in READ_COLUMNS and col in READ_COLUMNS[table]:return sqlite3.SQLITE_OK
   if action==sqlite3.SQLITE_FUNCTION and col=='json_extract':return sqlite3.SQLITE_OK
   return sqlite3.SQLITE_DENY
  c.set_authorizer(guard)
  c.execute('BEGIN')
  require(json.loads(exactly_one(c,'SELECT marker FROM host_identity WHERE singleton=1')[0])==marker)
  yield c
  require(port.marker()==marker)
 except (sqlite3.Error,TypeError,ValueError,KeyError,OSError) as e:
  if isinstance(e,Refused):raise
  raise Refused('peer unavailable') from e
 finally:c.close()

def setup(port,d,s):
 require(set(d)==COMMON|{'target_scope','target_worker_cap'} and d['role']=='owner')
 target=scope_of(d['target_scope']);h=cap_digest(d['target_worker_cap'])
 require(target.project==s.project and target.seat!=s.seat and target.generation==1 and target.epoch==0)
 with port.tx() as (c,_):
  port.authority(c,d['cap'],'send',s);online(c);require_reader_registry(c)
  require(not c.execute("SELECT 1 FROM sqlite_master WHERE name='peer_acl'").fetchone())
  owner=exactly_one(c,'SELECT owner_hash FROM host WHERE singleton=1')[0]
  workers=[x[0] for x in c.execute('SELECT worker_hash FROM authority')]
  app=exactly_one(c,'SELECT cap_hash FROM approval_source')[0]
  require(len(workers)==1 and owner not in workers and h not in [owner,app,*workers] and app not in workers)
  c.execute('CREATE TABLE peer_acl(sender_scope TEXT,recipient_scope TEXT,PRIMARY KEY(sender_scope,recipient_scope))')
  c.execute('CREATE TABLE peer_messages(seq INTEGER PRIMARY KEY AUTOINCREMENT,message_id TEXT UNIQUE,event_id TEXT UNIQUE,sender_scope TEXT,recipient_scope TEXT,kind TEXT,correlation_id TEXT,record TEXT)')
  c.execute('CREATE TABLE peer_receipts(message_id TEXT PRIMARY KEY,receipt_id TEXT UNIQUE,recipient_scope TEXT,received_utc INTEGER)')
  c.execute('INSERT INTO authority VALUES(?,?,?,?,?,0)',(target.project,target.seat,target.generation,target.epoch,h))
  register_reader(c,target,h)
  source_worker=exactly_one(c,'SELECT worker_hash FROM authority WHERE project=? AND seat=?',(s.project,s.seat))[0]
  require(binding_matches(c,s,source_worker))
  mark_managed(c,s);mark_managed(c,target)
  c.executemany('INSERT INTO peer_acl VALUES(?,?)',[(canon(asdict(s)),canon(asdict(target))),(canon(asdict(target)),canon(asdict(s)))])
  return {'registered':True,'scopes':[asdict(s),asdict(target)]}

def reauthorize(port,d,s):
 require(set(d)==COMMON|{'target_scope'} and d['role']=='owner')
 target=scope_of(d['target_scope'])
 require(target.project==s.project and target.seat!=s.seat)
 with port.tx() as (c,_):
  port.authority(c,d['cap'],'send',s);online(c);current(c,target)
  for sc in (s,target):
   worker=exactly_one(c,'SELECT worker_hash FROM authority WHERE project=? AND seat=?',(sc.project,sc.seat))[0]
   require(binding_matches(c,sc,worker))
  historic=[]
  for src,dst in c.execute('SELECT sender_scope,recipient_scope FROM peer_acl'):
   left,right=scope_of(json.loads(src)),scope_of(json.loads(dst))
   historic.append((left.project,left.seat,right.project,right.seat))
  require((s.project,s.seat,target.project,target.seat) in historic and (target.project,target.seat,s.project,s.seat) in historic)
  c.executemany('INSERT OR IGNORE INTO peer_acl VALUES(?,?)',[(canon(asdict(s)),canon(asdict(target))),(canon(asdict(target)),canon(asdict(s)))])
  return {'reauthorized':True,'scopes':[asdict(s),asdict(target)]}

def metadata(d,kind):
 m={k:d[k] for k in META if k in d}
 for x in m.values():require(type(x) is str and 0<len(x)<=1000)
 mandatory={'CONSULT':{'needed_decision'},'FAILURE':{'impact','resume_condition','evidence_ref'},
            'APPROVAL_NEEDED':{'needed_decision','impact','resume_condition'},'PROGRESS':{'impact','evidence_ref'}}
 require(mandatory.get(kind,set())<=set(m))
 return m

def get(c,id):
 row=exactly_one(c,'SELECT seq,event_id,sender_scope,recipient_scope,kind,correlation_id,record FROM peer_messages WHERE message_id=?',(ident(id),))
 seq,eid,src,dst,kind,corr,raw=row;r=json.loads(raw)
 require(type(r) is dict and set(r)==FIELDS and r['message_id']==id and r['kind']==kind and r['correlation_id']==corr)
 require(scope_of(r['sender_scope'])==scope_of(json.loads(src)) and scope_of(r['recipient_scope'])==scope_of(json.loads(dst)) and sha(r)==eid and body_digest(r['body'])==r['body_digest'])
 require(type(seq) is int and seq>0 and type(r['created_utc']) is int and r['sender_role'] in ('owner','worker') and r['recipient_role'] in ('owner','worker'))
 receipt=c.execute('SELECT receipt_id,recipient_scope,received_utc FROM peer_receipts WHERE message_id=?',(id,)).fetchone()
 if receipt:
  require(r['recipient_role']=='worker' and scope_of(json.loads(receipt[1]))==scope_of(json.loads(dst)) and receipt[0]==receipt_id(eid,r['recipient_scope']) and type(receipt[2]) is int and receipt[2]>=r['created_utc'])
  receipt={'receipt_id':receipt[0],'received_utc':receipt[2]}
 return {**r,'cursor':seq,'event_id':eid,'receipt':receipt}

def receipt_id(eid,scope):return sha(['PEER_RECEIVED',eid,scope])

def visible(r,s,role):
 sd=asdict(s)
 if role=='owner':return sd in (r['sender_scope'],r['recipient_scope'])
 return (r['sender_role']=='worker' and r['sender_scope']==sd) or (r['recipient_role']=='worker' and r['recipient_scope']==sd)

def emit(port,d,s):
 require(set(d)<=COMMON|{'id','target','kind','case_id','step_id','body','correlation_id'}|META)
 require(COMMON|{'id','target','kind','case_id','step_id','body'}<=set(d))
 id=ident(d['id']);kind=d['kind'];role=d['role'];case=ident(d['case_id']);step=ident(d['step_id']);body=d['body']
 digest=body_digest(body);m=metadata(d,kind)
 corr=ident(d['correlation_id']) if 'correlation_id' in d else None
 with port.tx() as (c,clock):
  online(c);authorize(c,d['cap'],role,s,s)
  if role=='worker':
   port.authority(c,d['cap'],'reply',s)
   if d['target']=='owner':
    require(kind in REPORTS);target=s;recipient='owner'
   else:
    target=scope_of(d['target']);recipient='worker'
    require(kind in {'REQUEST','REPLY','CONSULT'});assert_pair(c,s,target)
   classification='WORKER_REPORT_UNVERIFIED' if kind in REPORTS else 'PEER_WORK_MESSAGE'
  else:
   require(role=='owner' and kind=='HUMAN_RESPONSE')
   target=scope_of(d['target']);require(target==s);current(c,target);recipient='worker'
   classification='HUMAN_RESPONSE_NOT_AUTHORIZATION'
  record={'message_id':id,'sender_scope':asdict(s),'recipient_scope':asdict(target),'sender_role':role,'recipient_role':recipient,
          'kind':kind,'case_id':case,'step_id':step,'body':body,'body_digest':digest,'correlation_id':corr,
          'metadata':m,'classification':classification,'created_utc':clock}
  present=c.execute('SELECT 1 FROM peer_messages WHERE message_id=?',(id,)).fetchone()
  if present:
   old=get(c,id)
   require(all(old[k]==v for k,v in record.items() if k!='created_utc'))
   return {**old,'duplicate':True}
  if kind in ('REPLY','HUMAN_RESPONSE'):
   require(corr is not None)
   prior=get(c,corr)
   require((prior['case_id'],prior['step_id'])==(case,step))
   if kind=='REPLY':
    require(prior['kind'] in ('REQUEST','CONSULT') and prior['sender_role']==prior['recipient_role']=='worker' and prior['sender_scope']==asdict(target) and prior['recipient_scope']==asdict(s) and prior['receipt'] is not None)
   else:
    require(prior['kind'] in ('CONSULT','APPROVAL_NEEDED') and prior['sender_role']=='worker' and prior['recipient_role']=='owner' and prior['sender_scope']==asdict(target) and prior['recipient_scope']==asdict(s))
   require(not c.execute('SELECT 1 FROM peer_messages WHERE kind=? AND correlation_id=?',(kind,corr)).fetchone())
  elif corr is not None:
   # An optional linkage is not a grant: only link to an actually visible prior event.
   prior=get(c,corr);require(visible(prior,s,role) and prior['case_id']==case)
  eid=sha(record)
  c.execute('INSERT INTO peer_messages(message_id,event_id,sender_scope,recipient_scope,kind,correlation_id,record) VALUES(?,?,?,?,?,?,?)',
            (id,eid,canon(record['sender_scope']),canon(record['recipient_scope']),kind,corr,canon(record)))
  return {**get(c,id),'duplicate':False}

def receive(port,d,s):
 require(set(d)==COMMON|{'id'} and d['role']=='worker')
 with port.tx() as (c,now):
  online(c);authorize(c,d['cap'],'worker',s,s);port.authority(c,d['cap'],'reply',s)
  r=get(c,d['id']);require(r['recipient_role']=='worker' and r['recipient_scope']==asdict(s))
  if r['sender_role']=='worker':
   sender=scope_of(r['sender_scope']);current(c,sender);assert_pair(c,sender,s)
  rid=receipt_id(r['event_id'],r['recipient_scope'])
  if r['receipt'] is not None:return {'message_id':r['message_id'],**r['receipt'],'duplicate':True}
  c.execute('INSERT INTO peer_receipts VALUES(?,?,?,?)',(r['message_id'],rid,canon(r['recipient_scope']),now))
  return {'message_id':r['message_id'],'receipt_id':rid,'received_utc':now,'duplicate':False}

def read(port,d,s):
 op=d['op'];role=d['role'];target=scope_of(d['result_scope']) if 'result_scope' in d else s
 common=COMMON|{'result_scope'}
 require(set(d)<=common|({'id'} if op=='peer_read' else {'cursor','limit'}))
 with readonly(port) as c:
  authorize(c,d['cap'],role,s,target)
  if op=='peer_read':
   r=get(c,d['id']);require(visible(r,target,role));return r
  require(op=='peer_page')
  cursor,limit=d.get('cursor',0),d.get('limit',100)
  require(type(cursor) is int and 0<=cursor<=MAX_CURSOR and type(limit) is int and 1<=limit<=100)
  # Check semantic scope in both index columns and the durable event body.
  # Mismatch is a HOLD, not a result that vanishes from the page.
  items=[]
  q="""SELECT message_id,sender_scope,recipient_scope FROM peer_messages
      WHERE (json_extract(sender_scope,'$.project')=? AND json_extract(sender_scope,'$.seat')=?)
         OR (json_extract(recipient_scope,'$.project')=? AND json_extract(recipient_scope,'$.seat')=?)
         OR (json_extract(record,'$.sender_scope.project')=? AND json_extract(record,'$.sender_scope.seat')=?)
         OR (json_extract(record,'$.recipient_scope.project')=? AND json_extract(record,'$.recipient_scope.seat')=?)
      ORDER BY seq"""
  pair=(target.project,target.seat)
  for id,src,dst in c.execute(q,pair*4):
   r=get(c,id)
   scopes=(scope_of(r['sender_scope']),scope_of(r['recipient_scope']))
   require(scopes==(scope_of(json.loads(src)),scope_of(json.loads(dst))))
   if target in scopes:
    require(visible(r,target,role))
    if r['cursor']>cursor and len(items)<limit:items.append(r)
  return {'items':items,'next_cursor':items[-1]['cursor'] if items else cursor}

def run_peer(port,d,s):
 try:
  op=d['op']
  if op=='peer_setup':return setup(port,d,s)
  if op=='peer_reauthorize':return reauthorize(port,d,s)
  if op=='peer_emit':return emit(port,d,s)
  if op=='peer_receive':return receive(port,d,s)
  if op in ('peer_read','peer_page'):return read(port,d,s)
  raise Refused('peer operation')
 except (sqlite3.Error,TypeError,KeyError,ValueError) as e:
  if isinstance(e,Refused):raise
  raise Refused('peer refused') from e
