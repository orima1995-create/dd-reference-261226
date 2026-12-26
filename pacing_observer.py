"""Optional non-invasive B metadata consumer. No B imports, body/key/DB access,
network, polling, sending, wake, approval, or lifecycle writes. Caller supplies
already-authorized documented B API outputs. Source assertion is not host proof.
"""
import sqlite3,json,re,math,hashlib
from collections import Counter
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')
EID=re.compile(r'[0-9a-f]{64}\Z')
TABLES={'observer_scopes','observer_events','observer_unknown','observer_stops'}
SEAT={'NEW_REQUEST','NEXT_READY','SEAT_RESUMED'}
OWNER={'REPLY_COMMITTED','WORK_UNKNOWN','DELIVERY_UNKNOWN','APPROVAL_REQUIRED','APPROVAL_CONFIRMED','APPROVAL_DENIED'}
APPROVAL={'APPROVAL_REQUIRED','APPROVAL_CONFIRMED','APPROVAL_DENIED'}
COUNTS={'new_request_events':'NEW_REQUEST','next_ready_events':'NEXT_READY','seat_resumed_events':'SEAT_RESUMED','reply_committed_events':'REPLY_COMMITTED','work_unknown_events':'WORK_UNKNOWN','delivery_unknown_events':'DELIVERY_UNKNOWN','approval_required_events':'APPROVAL_REQUIRED','approval_confirmed_events':'APPROVAL_CONFIRMED','approval_denied_events':'APPROVAL_DENIED'}
def _id(s):
 if type(s) is not str or not ID.fullmatch(s):raise ValueError('opaque id')
 return s
def _num(x):
 if type(x) not in (float,int) or not math.isfinite(x) or x<0:raise ValueError('observation clock')
 return x
def _scope(s):
 if type(s) is not dict or set(s)!={'project','seat','generation','epoch'} or type(s['generation']) is not int or s['generation']<1 or type(s['epoch']) is not int or s['epoch']<0:raise ValueError('scope')
 _id(s['project']);_id(s['seat']);return s
def _j(s):return json.dumps(s,sort_keys=True,separators=(',',':'))
class Observer:
 def __init__(self,c=None,*,enabled=False):
  if type(enabled) is not bool:raise ValueError('explicit opt-in')
  self.c=c;self.enabled=enabled;self._failed=set()
  if not enabled:return
  if c is None:raise ValueError('independent observer store required')
  tabs={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
  if tabs-TABLES:raise ValueError('separate observer-only store required')
  with c:
   c.execute('CREATE TABLE IF NOT EXISTS observer_scopes(case_id TEXT NOT NULL,scope TEXT NOT NULL,PRIMARY KEY(case_id,scope))')
   c.execute('CREATE TABLE IF NOT EXISTS observer_events(event_id TEXT PRIMARY KEY,case_id TEXT NOT NULL,scope TEXT NOT NULL,direction TEXT NOT NULL,cursor INTEGER NOT NULL,kind TEXT NOT NULL,request_id TEXT,gate_id TEXT,event_utc REAL,expires_utc REAL,observed_at REAL NOT NULL,source TEXT NOT NULL)')
   c.execute('CREATE TABLE IF NOT EXISTS observer_unknown(case_id TEXT NOT NULL,reason TEXT NOT NULL,marker TEXT NOT NULL,PRIMARY KEY(case_id,reason,marker))')
   c.execute('CREATE TABLE IF NOT EXISTS observer_stops(case_id TEXT NOT NULL,scope TEXT NOT NULL,stopped_epoch INTEGER NOT NULL,observed_at REAL NOT NULL,PRIMARY KEY(case_id,scope,stopped_epoch))')
   for tab in sorted(TABLES):
    for op in ('UPDATE','DELETE'):c.execute(f"CREATE TRIGGER IF NOT EXISTS {tab}_{op.lower()} BEFORE {op} ON {tab} BEGIN SELECT RAISE(ABORT,'append only observer'); END")
 def register(self,case,scope):
  if not self.enabled:return {'status':'OFF'}
  try:
   _id(case);_scope(scope)
   old=[json.loads(x[0]) for x in self.c.execute('SELECT scope FROM observer_scopes WHERE case_id=?',(case,))]
   if any(x['project']!=scope['project'] for x in old):self._unknown(case,'case project conflict');return {'status':'UNKNOWN'}
   with self.c:self.c.execute('INSERT OR IGNORE INTO observer_scopes VALUES(?,?)',(case,_j(scope)))
   return {'status':'REGISTERED'}
  except (ValueError,sqlite3.Error):return {'status':'UNKNOWN'}
 def _unknown(self,case,reason,marker='batch',other=None):
  for k in {case,other or case}:self._failed.add(k)
  try:
   with self.c:self.c.executemany('INSERT OR IGNORE INTO observer_unknown VALUES(?,?,?)',[(k,reason,marker) for k in {case,other or case}])
  except sqlite3.Error:pass
 def _snapshot(self,snap,scope):
  # Strict documented fields only. No raw request/reply record payloads accepted.
  if type(snap) is not dict or set(snap)!={'host_lifecycle','holds','authority','records','receipts'}:raise ValueError('snapshot metadata absent')
  if type(snap['records']) is not list or type(snap['authority']) is not list:raise ValueError('snapshot metadata')
  records={}
  for row in snap['records']:
   if type(row) is not dict or set(row)!={'scope','delivery','state','attempt','expires','id','reply_id'}:raise ValueError('nonmetadata record')
   rid=_id(row['id']);rs=_scope(row['scope'])
   if rid in records:raise ValueError('ambiguous request')
   records[rid]=rs
  auth=[r for r in snap['authority'] if type(r) is list and len(r)==5 and (r[0],r[1])==(scope['project'],scope['seat'])]
  if len(auth)!=1:raise ValueError('scope authority absent')
  _,_,gen,epoch,stopped=auth[0]
  if type(gen) is not int or type(epoch) is not int or type(stopped) is not int or stopped not in (0,1) or gen<scope['generation'] or epoch<scope['epoch']:raise ValueError('authority drift')
  return records,(gen,epoch,stopped)
 def observe(self,case,scope,direction,events,snapshot,*,observed_at,source='SYNTHETIC_FIXTURE'):
  # Never called inside B transaction or as a delivery hook. Input metadata is a copy
  # of an existing consumer result, not a replacement for that result.
  if not self.enabled:return {'status':'OFF'}
  try:
   _id(case);_scope(scope);stamp=_num(observed_at)
   if source not in ('SYNTHETIC_FIXTURE','RECORDED_METADATA') or direction not in ('owner','seat') or type(events) is not list:raise ValueError('batch metadata')
   s=_j(scope)
   if not self.c.execute('SELECT 1 FROM observer_scopes WHERE case_id=? AND scope=?',(case,s)).fetchone():raise ValueError('unregistered case scope')
   rs,auth=self._snapshot(snapshot,scope)
   if auth[0]==scope['generation'] and auth[1]==scope['epoch']+1 and auth[2]==1:
    with self.c:self.c.execute('INSERT OR IGNORE INTO observer_stops VALUES(?,?,?,?)',(case,s,auth[1],stamp))
   previous=0;unknown=False
   for ev in events:
    fields={'cursor','event_id','kind','request_id'}
    if type(ev) is not dict or not fields<=set(ev):raise ValueError('event metadata')
    kind=ev['kind'];rid=ev['request_id'];eid=ev['event_id'];cursor=ev['cursor']
    if type(eid) is not str or not EID.fullmatch(eid) or type(cursor) is not int or cursor<=previous or kind not in (OWNER if direction=='owner' else SEAT):raise ValueError('event order or direction')
    previous=cursor
    gate=event_utc=expires=None
    if kind in APPROVAL:
     if set(ev)!=fields|{'gate_id','cause','event_utc','expires_utc','scope'} or ev['cause'] not in ('OWNER_APPROVAL_REQUIRED','APP_APPROVAL_REQUIRED'):raise ValueError('approval metadata')
     gate=_id(ev['gate_id']);_id(rid);es=_scope(ev['scope']);event_utc=_num(ev['event_utc']);expires=_num(ev['expires_utc'])
     if event_utc>=expires:raise ValueError('approval chronology')
    elif kind=='SEAT_RESUMED':
     if set(ev)!=fields or rid is not None or direction!='seat':raise ValueError('resume metadata')
     es=scope # Exact-authority seat stream alone, not inferred owner history.
    else:
     if set(ev)!=fields:raise ValueError('unexpected event payload')
     _id(rid);es=rs.get(rid)
     if es is None:raise ValueError('missing canonical request scope')
    expected=hashlib.sha256(json.dumps([kind,direction,gate if kind in APPROVAL else rid,es],sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if eid!=expected:raise ValueError('canonical event correlation missing')
    if es!=scope:
     # Owner history may return a different generation/epoch; never attribute it
     # to this case. Record incompleteness, not a fabricated zero.
     unknown=True;self._unknown(case,'historical scope mismatch',eid);continue
    identity=(eid,case,s,direction,cursor,kind,rid,gate,event_utc,expires)
    old=self.c.execute('SELECT event_id,case_id,scope,direction,cursor,kind,request_id,gate_id,event_utc,expires_utc,source FROM observer_events WHERE event_id=?',(eid,)).fetchone()
    if old:
     if tuple(old)!=identity+(source,):
      unknown=True;self._unknown(case,'event identity conflict',eid,old[1])
     continue
    # Cursor values have gaps across direction and scope; no contiguous-sequence assumption.
    oldcur=self.c.execute('SELECT case_id,event_id FROM observer_events WHERE scope=? AND direction=? AND cursor=?',(s,direction,cursor)).fetchone()
    if oldcur:
     unknown=True;self._unknown(case,'cursor conflict',eid,oldcur[0]);continue
    with self.c:self.c.execute('INSERT INTO observer_events VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',identity+(stamp,source))
   return {'status':'UNKNOWN' if unknown or case in self._failed or self.c.execute('SELECT 1 FROM observer_unknown WHERE case_id=?',(case,)).fetchone() else 'OBSERVED_METADATA'}
  except (ValueError,TypeError,KeyError,sqlite3.Error):
   # Error text/raw input not persisted. Explicit missing observer evidence.
   if isinstance(case,str) and ID.fullmatch(case):self._unknown(case,'missing or invalid metadata')
   return {'status':'UNKNOWN'}
 def report(self,case):
  out={'status':'OFF' if not self.enabled else 'UNKNOWN','transport':None,'observed_retained':None,'observed_stop':None,'actual_wakes':None,'owner_passes':None,'official_remaining':None,'inference_tokens':None,'auto_stop':False,'auto_complete':False,'capture_complete':False,'scope_provenance':'B consumer metadata only; actual runtime identity and complete capture unproved'}
  if not self.enabled:return out
  try:
   _id(case)
   registered=self.c.execute('SELECT 1 FROM observer_scopes WHERE case_id=?',(case,)).fetchone()
   if not registered:return out
   observed=Counter(dict(self.c.execute('SELECT kind,count(*) FROM observer_events WHERE case_id=? GROUP BY kind',(case,))))
   metrics={k:observed[v] for k,v in COUNTS.items()}
   out['observed_retained']={'events':sum(observed.values()),**metrics,'is_complete':False}
   out['observed_stop']=bool(self.c.execute('SELECT 1 FROM observer_stops WHERE case_id=?',(case,)).fetchone()) if self.c.execute('SELECT 1 FROM observer_stops WHERE case_id=?',(case,)).fetchone() else None
   missing=case in self._failed or self.c.execute('SELECT 1 FROM observer_unknown WHERE case_id=?',(case,)).fetchone()
   if not missing and observed:out.update(status='OBSERVED_METADATA',transport={k:v if v else None for k,v in metrics.items()})
   # Counts only retained observed events; authoritative zero/complete activity cannot be inferred.
   out['actions']=['review observed B delivery/work uncertainty; no retry or STOP automatically'] if observed['WORK_UNKNOWN'] or observed['DELIVERY_UNKNOWN'] else []
   return out
  except (ValueError,sqlite3.Error):return out
 def combined_report(self,case,pacing_connection,start,end):
  # Explicit independent pacing author supplies owner passes and activity capture.
  # No B metadata is turned into a pacing acceptance/wake, no mutation.
  out=self.report(case)
  try:
   import pacing_engine
   result=pacing_engine.report(pacing_connection,case,start,end) if self.enabled else None
   projects={json.loads(x[0])['project'] for x in self.c.execute('SELECT scope FROM observer_scopes WHERE case_id=?',(case,))} if self.enabled else set()
   out['pacing']=result if result and projects=={result['provenance']['project_id']} else None
  except (ImportError,ValueError,sqlite3.Error,TypeError):out['pacing']=None
  return out
