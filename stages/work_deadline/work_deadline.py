"""Opt-in public synthetic deadline stage; reuses the unchanged local fixture host.
No platform wake, production authority, shell automation, external network, or live data.
"""
import json,pathlib,sys,time,sqlite3
from dataclasses import asdict
_ENGINE=pathlib.Path(__file__).resolve().parents[2]/'engine'
sys.path.insert(0,str(_ENGINE))
from direct_core import Direct,Scope,Refused,ident,hint,verify_hint,body_digest,bound_ttl
from host_cli import LocalPort,run as base_run

MAX_WORK_SECONDS=90

def _bounded_lease(value):
 if type(value) is not int or not 1<=value<=MAX_WORK_SECONDS:raise Refused('finite work lease')
 return value

class DeadlineDirect(Direct):
 """Explicit owner-granted absolute work cutoff; original delivery cutoff remains."""
 def send(self,cap,s,rid,body,now,ttl=30,*,work_deadline=None):
  ident(rid);digest=body_digest(body);bound_ttl(ttl)
  if work_deadline is not None and (type(now) is not int or type(work_deadline) is not int or not now+ttl<=work_deadline<=now+MAX_WORK_SECONDS):raise Refused('explicit finite work deadline')
  def save(rows):
   r=rows.get(rid)
   if r:
    if r['scope']!=asdict(s) or r['body_digest']!=digest or r.get('work_deadline')!=work_deadline or work_deadline is not None and r.get('delivery_ttl')!=ttl:raise Refused('collision or deadline changed')
    return {'id':rid,'duplicate':True,'delivery':r['delivery']}
   r={'scope':asdict(s),'body':body,'body_digest':digest,'delivery':'UNKNOWN','state':'PENDING','expires':now+ttl,'attempt':0,'reply':None}
   if work_deadline is not None:r.update(work_deadline=work_deadline,delivery_ttl=ttl)
   rows[rid]=r
   return {'id':rid,'duplicate':False,'delivery':'UNKNOWN'}
  out=self.port.transact(cap,'send',s,save)
  if out['duplicate']:return out
  try:self.port.emit(hint(rid))
  except OSError:return out
  def mark(rows):
   rows[rid]['delivery']='SAVED'
   return {'id':rid,'duplicate':False,'delivery':'SAVED'}
  try:return self.port.transact(cap,'send',s,mark)
  except Refused:return out
 def claim(self,cap,s,rid,payload,now,lease=30):
  ident(rid);_bounded_lease(lease)
  if not verify_hint(payload,rid):raise Refused('hint mismatch')
  def take(rows):
   r=rows.get(rid)
   if not r or r['scope']!=asdict(s) or r['state']!='PENDING' or r['delivery']!='SAVED' or now>=r['expires']:raise Refused('no eligible request')
   if any(x['scope']['seat']==s.seat and x['scope']['generation']==s.generation and x['state']=='ACTIVE' for x in rows.values()):raise Refused('already active')
   first=next((k for k,x in rows.items() if x['scope']==asdict(s) and x['state']=='PENDING' and now<x['expires']),None)
   if first!=rid:raise Refused('FIFO')
   if 'work_deadline' not in r:bound_ttl(lease)
   r.update(state='ACTIVE',attempt=1,claimed=now,lease_until=min(now+lease,r.get('work_deadline',r['expires'])))
   return {'request_id':rid,'scope':asdict(s),'attempt':1,'body':r['body'],'lease_until':r['lease_until']}
  return self.port.transact(cap,'claim',s,take,evidence=payload)
 def next_hint(self,cap,s,now):
  def head(rows):
   if any(r['scope']['seat']==s.seat and r['scope']['generation']==s.generation and r['state']=='ACTIVE' for r in rows.values()):return None
   rid=next((k for k,r in rows.items() if r['scope']==asdict(s) and r['state']=='PENDING' and now<r['expires']),None)
   return hint(rid) if rid and rows[rid]['delivery']=='SAVED' else None
  return self.port.transact(cap,'next',s,head)

# The legacy host and all its permission, STOP, restart, event and approval logic
# remain the authority. This optional entry only accepts newly named fixture stores.
def run(path,d):
 p=pathlib.Path(path).absolute()
 if not p.parent.name.startswith('fixture-b-host-deadline-'):raise Refused('deadline-stage fresh synthetic fixture only')
 op=d['op']
 if op not in ('send','guarded_send','claim','next'):return base_run(p,d)
 s=Scope(**d['scope']);port=LocalPort(p);core=DeadlineDirect(port);now=int(time.time());cap=d['cap']
 if op in ('send','guarded_send'):
  if op=='guarded_send':
   port.approval_gate=(ident(d['gate_id']),ident(d['id']))
   if d.get('work_deadline') is not None:
    gate=port.approval_status(cap,s,d['gate_id']);limit=d['work_deadline']
    if gate['request_id']!=d['id'] or gate['state'] not in ('APPROVED','CONSUMED') or type(limit) is not int or limit>gate['expires_utc']:raise Refused('work deadline exceeds approved window')
  out=core.send(cap,s,d['id'],d['body'],now,d.get('ttl',30),work_deadline=d.get('work_deadline'))
  if out['delivery']=='UNKNOWN':
   try:port.mark_unknown(cap,s,d['id'])
   except Refused:pass
  return out
 if op=='claim':return core.claim(cap,s,d['id'],d['hint'],now,d.get('lease',30))
 wait=d.get('wait',0)
 if type(wait) is not int or not 0<=wait<=10:raise Refused('finite wait required')
 until=time.monotonic()+wait
 while True:
  out=core.next_hint(cap,s,int(time.time()))
  if out is not None or time.monotonic()>=until:return {'hint':out}
  time.sleep(min(.1,max(0,until-time.monotonic())))

if __name__=='__main__':
 try:print(json.dumps({'ok':True,'result':run(sys.argv[1],json.load(sys.stdin))},ensure_ascii=True))
 except (Refused,ValueError,KeyError,TypeError,sqlite3.Error,OSError):print(json.dumps({'ok':False,'status':'REFUSED_OR_HOLD'}));sys.exit(2)