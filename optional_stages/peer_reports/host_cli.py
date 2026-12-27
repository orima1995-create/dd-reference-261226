"""A-free local fixture-only host. No actual native wake, network or production auth."""
import sqlite3,json,hashlib,hmac,time,secrets,sys
from contextlib import closing,contextmanager
from pathlib import Path
from dataclasses import asdict
from direct_core import Direct,Scope,Refused,hint,verify_hint,ident

def safe_path(path):
 p=Path(path).absolute()
 if p.name!='b-host.sqlite3' or not p.parent.name.startswith('fixture-b-host-') or p.parent.is_symlink() or p.is_symlink() or p.resolve()!=p:raise Refused('fixture-only path')
 if not p.parent.is_dir():raise Refused('fixture directory absent')
 return p
def digest(c):
 if not isinstance(c,str) or len(c)<32:raise Refused('fixture capability')
 return hashlib.sha256(c.encode()).hexdigest()
class LocalPort:
 def __init__(self,path):self.path=safe_path(path);self.approval_gate=None
 def marker(self):
  st=self.path.stat();return {'version':1,'path':str(self.path),'device':st.st_dev,'inode':st.st_ino}
 @classmethod
 def create(cls,path,owner,worker,scope,approval_app=None,managed_epoch=False):
  if type(managed_epoch) is not bool:raise Refused('managed_epoch must be bool')
  if managed_epoch and digest(owner)==digest(worker):raise Refused('managed owner and worker must be distinct')
  if approval_app is not None and (digest(approval_app)==digest(owner) or digest(approval_app)==digest(worker)):raise Refused('approval authority must be distinct')
  p=cls(path);fd=p.path.open('xb');fd.close()
  with closing(sqlite3.connect(p.path)) as c,c:
   c.executescript('create table host(singleton integer primary key check(singleton=1),owner_hash text,clock integer);create table authority(project text,seat text,generation integer,epoch integer,worker_hash text,stopped integer,primary key(project,seat));create table records(id text primary key,record text);create table receipts(id text primary key,event_id text unique,payload text,scope text,committed_at integer);create table events(seq integer primary key autoincrement,event_id text unique,kind text,direction text,request_id text,scope text);create table host_identity(singleton integer primary key check(singleton=1),marker text);create table restart_holds(seat text,generation integer,request_id text primary key);create table host_lifecycle(singleton integer primary key check(singleton=1),session integer,online integer);create table approval_source(singleton integer primary key check(singleton=1),cap_hash text);create table approval_waits(gate_id text primary key,request_id text unique,scope text,cause text,created integer,expires integer,status text,receipt_id text unique,approved_at integer)');c.execute('insert into approval_source values(1,?)',(digest(approval_app) if approval_app else None,));c.execute('insert into host_lifecycle values(1,0,1)');c.execute('insert into host_identity values(1,?)',(json.dumps(p.marker(),sort_keys=True),));c.execute('insert into host values(1,?,?)',(digest(owner),int(time.time())));c.execute('insert into authority values(?,?,?,?,?,0)',(scope.project,scope.seat,scope.generation,scope.epoch,digest(worker)))
   from canonical_reply import install_reader_registry,register_reader,mark_managed
   install_reader_registry(c)
   register_reader(c,scope,digest(worker))
   if managed_epoch:mark_managed(c,scope)
  return p
 @contextmanager
 def tx(self):
  if not self.path.is_file():raise Refused('host absent')
  c=sqlite3.connect(self.path,timeout=3)
  try:
   c.execute('begin immediate');marker=c.execute('select marker from host_identity where singleton=1').fetchone();
   if not marker or json.loads(marker[0])!=self.marker():raise Refused('host identity mismatch')
   clock=int(time.time());old=c.execute('select clock from host where singleton=1').fetchone()[0]
   if clock<old:raise Refused('clock rollback HOLD')
   c.execute('update host set clock=? where singleton=1',(clock,));yield c,clock;c.commit()
  except BaseException:c.rollback();raise
  finally:c.close()
 def owner(self,c,cap):
  if not hmac.compare_digest(c.execute('select owner_hash from host where singleton=1').fetchone()[0],digest(cap)):raise Refused('owner auth')
 def authority(self,c,cap,operation,s):
  a=c.execute('select generation,epoch,worker_hash,stopped from authority where project=? and seat=?',(s.project,s.seat)).fetchone()
  if not a or (a[0],a[1],a[3])!=(s.generation,s.epoch,0):raise Refused('scope stale or stopped')
  if operation in ('send','status'):self.owner(c,cap)
  elif operation in ('claim','reply','next'):
   if not hmac.compare_digest(a[2],digest(cap)):raise Refused('actor auth')
   from canonical_reply import require_managed_worker
   require_managed_worker(c,s,a[2])
   if c.execute('select 1 from restart_holds where seat=? and generation=?',(s.seat,s.generation)).fetchone():raise Refused('restart uncertain HOLD')
  else:raise Refused('unknown operation')
 def event(self,c,kind,direction,rid,scope):
  scope=asdict(scope) if isinstance(scope,Scope) else scope;canonical=json.dumps([kind,direction,rid,scope],sort_keys=True,separators=(',',':'));eid=hashlib.sha256(canonical.encode()).hexdigest();c.execute('insert or ignore into events(event_id,kind,direction,request_id,scope) values(?,?,?,?,?)',(eid,kind,direction,rid,json.dumps(scope,sort_keys=True,separators=(',',':'))))
 def transact(self,cap,operation,scope,fn,*,evidence=None):
  with self.tx() as (c,clock):
   self.authority(c,cap,operation,scope)
   if c.execute('select online from host_lifecycle').fetchone()!=(1,):
    if operation=='next':return None
    if operation in ('send','claim','reply'):raise Refused('host offline')
   if operation=='send' and self.approval_gate is not None:
    gate,rid=self.approval_gate;g=c.execute('select request_id,scope,expires,status from approval_waits where gate_id=?',(gate,)).fetchone()
    if not g or g[0]!=rid or json.loads(g[1])!=asdict(scope) or clock>=g[2] or g[3] not in ('APPROVED','CONSUMED'):raise Refused('approval absent expired or stale')
   if operation=='claim':
    rid=evidence.get('request_id') if isinstance(evidence,dict) else None;rec=c.execute('select payload,scope from receipts where id=?',(rid,)).fetchone()
    if not rec or json.loads(rec[0])!=evidence or json.loads(rec[1])!=asdict(scope):raise Refused('trusted receipt absent')
   rows={k:json.loads(v) for k,v in c.execute('select id,record from records order by rowid')};before={k:r['state'] for k,r in rows.items()};out=fn(rows)
   if operation=='send' and self.approval_gate is None and isinstance(out,dict) and out.get('id') and c.execute('select 1 from approval_waits where request_id=?',(out['id'],)).fetchone():raise Refused('registered approval gate required')
   if operation=='next' and out is not None:
    rec=c.execute('select payload,scope from receipts where id=?',(out['request_id'],)).fetchone()
    if not rec or json.loads(rec[0])!=out or json.loads(rec[1])!=asdict(scope):return None
   for k,v in rows.items():c.execute('insert into records values(?,?) on conflict(id) do update set record=excluded.record',(k,json.dumps(v,separators=(',',':'))))
   if operation=='send' and self.approval_gate is not None:
    if rid not in rows or rows[rid]['scope']!=asdict(scope):raise Refused('approved request correlation')
    c.execute("update approval_waits set status='CONSUMED' where gate_id=? and status='APPROVED'",(gate,))
   if operation=='reply':
    changed=[(rid,r) for rid,r in rows.items() if r['state']=='REPLIED' and before.get(rid)!='REPLIED']
    for rid,r in changed:self.event(c,'REPLY_COMMITTED','owner',rid,scope)
    if changed:
     for rid,r in rows.items():
      if r['scope']!=asdict(scope) or r['state']!='PENDING' or clock>=r['expires']:continue
      rec=c.execute('select 1 from receipts where id=?',(rid,)).fetchone()
      if rec:self.event(c,'NEXT_READY','seat',rid,scope)
      break
   return out
 def emit(self,payload):
  rid=ident(payload.get('request_id'))
  if not verify_hint(payload,rid):raise Refused('bad event')
  with self.tx() as (c,clock):
   if c.execute('select online from host_lifecycle').fetchone()!=(1,):raise OSError('host offline')
   row=c.execute('select record from records where id=?',(rid,)).fetchone()
   if not row:raise Refused('commit absent')
   r=json.loads(row[0]);s=r['scope'];a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(s['project'],s['seat'])).fetchone()
   if a!=(s['generation'],s['epoch'],0) or clock>=r['expires']:raise OSError('emit rejected by current authority')
   c.execute('insert into receipts values(?,?,?,?,?)',(rid,secrets.token_hex(16),json.dumps(payload,separators=(',',':')),json.dumps(s,separators=(',',':')),clock));self.event(c,'NEW_REQUEST','seat',rid,s)
 def next(self,cap,s,wait):
  if type(wait) is not int or not 0<=wait<=10:raise Refused('finite wait required')
  until=time.monotonic()+wait
  while True:
   out=Direct(self).next_hint(cap,s,int(time.time()))
   if out is not None:return out
   if time.monotonic()>=until:return None
   time.sleep(min(.1,max(0,until-time.monotonic())))
 def stop(self,cap,s):
  with self.tx() as (c,_):
   self.authority(c,cap,'send',s)
   for rid,v in c.execute('select id,record from records'):
    r=json.loads(v)
    if r['scope']==asdict(s) and r['state']=='ACTIVE':self.event(c,'WORK_UNKNOWN','owner',rid,s)
   c.execute('update authority set epoch=epoch+1,stopped=1 where project=? and seat=?',(s.project,s.seat));return {'stopped':True,'epoch':s.epoch+1}
 def resume(self,cap,s):
  with self.tx() as (c,_):
   self.owner(c,cap);a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(s.project,s.seat)).fetchone()
   if a!=(s.generation,s.epoch,1):raise Refused('explicit current stopped scope required')
   c.execute('update authority set epoch=epoch+1,stopped=0 where project=? and seat=?',(s.project,s.seat));self.event(c,'SEAT_RESUMED','seat',None,{**asdict(s),'epoch':s.epoch+1});return {'stopped':False,'epoch':s.epoch+1}
 def reconcile_restart(self,cap):
  with self.tx() as (c,now):
   self.owner(c,cap)
   if c.execute('pragma integrity_check').fetchone()!=('ok',):raise Refused('integrity HOLD')
   rows={k:json.loads(v) for k,v in c.execute('select id,record from records')};receipts={rid:(payload,scope) for rid,payload,scope in c.execute('select id,payload,scope from receipts')}
   for rid,(payload,scope) in receipts.items():
    r=rows.get(rid)
    if not r or json.loads(payload)!=hint(rid) or json.loads(scope)!=r['scope']:raise Refused('receipt reconciliation HOLD')
   for rid,r in rows.items():
    if (r['delivery']=='SAVED' or r['state'] in ('ACTIVE','REPLIED')) and rid not in receipts:raise Refused('missing receipt HOLD')
    if r['state']=='REPLIED':self.event(c,'REPLY_COMMITTED','owner',rid,r['scope'])
    if r['state']=='ACTIVE':
     c.execute('insert or ignore into restart_holds values(?,?,?)',(r['scope']['seat'],r['scope']['generation'],rid));self.event(c,'WORK_UNKNOWN','owner',rid,r['scope'])
   c.execute('update host_lifecycle set session=session+1,online=1 where singleton=1');session=c.execute('select session from host_lifecycle').fetchone()[0]
   return {'host_session':session,'known_receipts':len(receipts),'known_replies':sum(r['state']=='REPLIED' for r in rows.values()),'unresolved_active':sum(r['state']=='ACTIVE' for r in rows.values()),'extra_emit':0,'reconciled':True}
 def close_host(self,cap):
  with self.tx() as (c,_):
   self.owner(c,cap);c.execute('update host_lifecycle set online=0 where singleton=1');return {'closed':True}
 def approval_wait(self,cap,s,gate,rid,cause,ttl):
  ident(gate);ident(rid)
  if cause not in ('OWNER_APPROVAL_REQUIRED','APP_APPROVAL_REQUIRED') or type(ttl) is not int or not 1<=ttl<=1800:raise Refused('approval metadata')
  with self.tx() as (c,now):
   self.authority(c,cap,'send',s);old=c.execute('select request_id,scope,cause,created,expires,status from approval_waits where gate_id=?',(gate,)).fetchone()
   if old:
    if (old[0],json.loads(old[1]),old[2],old[4]-old[3])!=(rid,asdict(s),cause,ttl):raise Refused('approval collision')
    return {'gate_id':gate,'state':old[5],'duplicate':True}
   if c.execute('select 1 from records where id=?',(rid,)).fetchone() or c.execute('select 1 from approval_waits where request_id=?',(rid,)).fetchone():raise Refused('approval must precede request')
   c.execute("insert into approval_waits values(?,?,?,?,?,?,'WAITING',NULL,NULL)",(gate,rid,json.dumps(asdict(s),sort_keys=True,separators=(',',':')),cause,now,now+ttl));self.event(c,'APPROVAL_REQUIRED','owner',gate,s);return {'gate_id':gate,'state':'WAITING','duplicate':False}
 def approval_confirm(self,cap,s,gate,receipt,decision="APPROVED"):
  if decision not in ("APPROVED","DENIED"):raise Refused("approval decision")
  ident(gate);ident(receipt)
  with self.tx() as (c,now):
   expected=c.execute('select cap_hash from approval_source').fetchone()[0]
   if not expected or not hmac.compare_digest(expected,digest(cap)):raise Refused('approval app auth')
   a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(s.project,s.seat)).fetchone()
   g=c.execute('select scope,expires,status,receipt_id from approval_waits where gate_id=?',(gate,)).fetchone()
   if not g or a!=(s.generation,s.epoch,0) or json.loads(g[0])!=asdict(s) or now>=g[1]:raise Refused('approval stale expired or stopped')
   if g[2] in ('APPROVED','CONSUMED','DENIED'):
    if g[3]!=receipt or (g[2]=='DENIED')!=(decision=='DENIED'):raise Refused('approval receipt collision')
    return {'gate_id':gate,'state':g[2],'duplicate':True}
   if g[2]!='WAITING' or c.execute('select 1 from approval_waits where receipt_id=?',(receipt,)).fetchone():raise Refused('approval invalid')
   c.execute('update approval_waits set status=?,receipt_id=?,approved_at=? where gate_id=?',(decision,receipt,now,gate));self.event(c,'APPROVAL_CONFIRMED' if decision=='APPROVED' else 'APPROVAL_DENIED','owner',gate,s);return {'gate_id':gate,'state':decision,'duplicate':False}
 def approval_status(self,cap,s,gate):
  with self.tx() as (c,now):
   self.owner(c,cap);g=c.execute('select request_id,scope,cause,created,expires,status from approval_waits where gate_id=?',(gate,)).fetchone()
   if not g or json.loads(g[1])!=asdict(s):raise Refused('approval scope')
   a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(s.project,s.seat)).fetchone();state='STALE_OR_STOPPED' if a!=(s.generation,s.epoch,0) else 'EXPIRED' if now>=g[4] and g[5]!='CONSUMED' else g[5];return {'gate_id':gate,'request_id':g[0],'cause':g[2],'created_utc':g[3],'expires_utc':g[4],'state':state}
 def mark_unknown(self,cap,s,rid):
  with self.tx() as (c,_):
   self.authority(c,cap,'send',s);row=c.execute('select record from records where id=?',(rid,)).fetchone()
   if row:
    r=json.loads(row[0])
    if r['scope']==asdict(s) and r['delivery']=='UNKNOWN':self.event(c,'DELIVERY_UNKNOWN','owner',rid,s)
 def events(self,cap,s,direction,cursor):
  if direction not in ('owner','seat') or type(cursor) is not int or cursor<0:raise Refused('event query')
  with self.tx() as (c,now):
   if direction=='owner':
    self.owner(c,cap);a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(s.project,s.seat)).fetchone()
    if not a or s.generation>a[0] or s.epoch>a[1]:raise Refused('unknown owner scope')
    # Owner history is scoped by project+seat, never by currently live epoch alone.
    for rid,v in c.execute('select id,record from records'):
     r=json.loads(v);rs=r['scope']
     if (rs['project'],rs['seat'])!=(s.project,s.seat):continue
     if r['state']=='REPLIED':self.event(c,'REPLY_COMMITTED','owner',rid,rs)
     if r['delivery']=='UNKNOWN' and now>=r['expires']:self.event(c,'DELIVERY_UNKNOWN','owner',rid,rs)
     if r['state']=='ACTIVE' and (now>=r['lease_until'] or (rs['generation'],rs['epoch'],0)!=a):self.event(c,'WORK_UNKNOWN','owner',rid,rs)
    rows=c.execute("select seq,event_id,kind,request_id,scope from events where direction='owner' and json_extract(scope,'$.project')=? and json_extract(scope,'$.seat')=? and seq>? order by seq limit 100",(s.project,s.seat,cursor))
   else:
    self.authority(c,cap,'next',s);key=json.dumps(asdict(s),sort_keys=True,separators=(',',':'));rows=c.execute('select seq,event_id,kind,request_id,scope from events where scope=? and direction=? and seq>? order by seq limit 100',(key,direction,cursor))
   out=[]
   for seq,eid,kind,rid,event_scope in rows:
    item={'cursor':seq,'event_id':eid,'kind':kind,'request_id':rid}
    if kind in ('APPROVAL_REQUIRED','APPROVAL_CONFIRMED','APPROVAL_DENIED'):
     g=c.execute('select request_id,cause,created,expires,approved_at,scope from approval_waits where gate_id=?',(rid,)).fetchone()
     if not g or json.loads(g[5])!=json.loads(event_scope):raise Refused('approval event missing canonical metadata')
     item.update({'gate_id':rid,'request_id':g[0],'cause':g[1],'event_utc':g[2] if kind=='APPROVAL_REQUIRED' else g[4],'expires_utc':g[3],'scope':json.loads(g[5])})
    out.append(item)
   return out
 def snapshot(self,cap):
  with self.tx() as (c,now):
   self.owner(c,cap);holds=[]
   for rid,v in c.execute('select id,record from records'):
    r=json.loads(v);rs=r['scope'];a=c.execute('select generation,epoch,stopped from authority where project=? and seat=?',(rs['project'],rs['seat'])).fetchone()
    if r['state']=='ACTIVE' and (now>=r['lease_until'] or (rs['generation'],rs['epoch'],0)!=a or c.execute('select 1 from restart_holds where request_id=?',(rid,)).fetchone()):holds.append({'request_id':rid,'scope':rs,'status':'UNRESOLVED_HOLD','resolution_required':'independent verified termination and side-effect evidence; owner-reviewed explicit recovery; no release operation implemented'})
   return {'host_lifecycle':list(c.execute('select session,online from host_lifecycle').fetchone()),'holds':holds,'authority':[list(a) for a in c.execute('select project,seat,generation,epoch,stopped from authority')],'records':[{k:r[k] for k in ('scope','delivery','state','attempt','expires')}|{'id':rid,'reply_id':r['reply']['id'] if r['reply'] else None} for rid,v in c.execute('select id,record from records') for r in [json.loads(v)]],'receipts':c.execute('select count(*) from receipts').fetchone()[0]}
def run(path,d):
 op=d['op'];s=Scope(**d['scope']) if 'scope' in d else None
 if op=='init':LocalPort.create(path,d['owner'],d['worker'],s,d.get('approval_app'),d.get('managed_epoch',False));return {'created':True}
 p=LocalPort(path);core=Direct(p);now=int(time.time());cap=d['cap']
 if op=='reader_renew':
  from canonical_reply import renew_reader
  return renew_reader(p,d,s)
 if op in ('peer_setup','peer_reauthorize','peer_emit','peer_receive','peer_read','peer_page'):
  from peer_signals import run_peer
  return run_peer(p,d,s)
 if op in ('reply_read','reply_page'):
  from canonical_reply import read_reply_operation
  return read_reply_operation(p,d,s)
 if op=='approval_wait':return p.approval_wait(cap,s,d['gate_id'],d['request_id'],d['cause'],d['ttl'])
 if op=='approval_confirm':return p.approval_confirm(cap,s,d['gate_id'],d['receipt_id'])
 if op=='approval_reject':return p.approval_confirm(cap,s,d['gate_id'],d['receipt_id'],'DENIED')
 if op=='approval_status':return p.approval_status(cap,s,d['gate_id'])
 if op in ('send','guarded_send'):
  if op=='guarded_send':p.approval_gate=(ident(d['gate_id']),ident(d['id']))
  out=core.send(cap,s,d['id'],d['body'],now,d.get('ttl',30))
  if out['delivery']=='UNKNOWN':
   try:p.mark_unknown(cap,s,d['id'])
   except Refused:pass
  return out
 if op=='next':return {'hint':p.next(cap,s,d.get('wait',0))}
 if op=='claim':return core.claim(cap,s,d['id'],d['hint'],now,d.get('lease',30))
 if op=='reply':return core.reply(cap,s,d['id'],d['reply_id'],d['attempt'],d['body'],now)
 if op=='stop':return p.stop(cap,s)
 if op=='resume':return p.resume(cap,s)
 if op=='snapshot':return p.snapshot(cap)
 if op=='reconcile_restart':return p.reconcile_restart(cap)
 if op=='events':return {'events':p.events(cap,s,d['direction'],d.get('cursor',0))}
 if op=='observe':return core.observation(cap,s,d['id'],now)
 raise Refused('operation')
if __name__=='__main__':
 try:print(json.dumps({'ok':True,'result':run(sys.argv[1],json.load(sys.stdin))},ensure_ascii=True))
 except (Refused,ValueError,KeyError,TypeError,sqlite3.Error,OSError):print(json.dumps({'ok':False,'status':'REFUSED_OR_HOLD'}));sys.exit(2)



