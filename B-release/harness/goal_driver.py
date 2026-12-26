"""External goal driver; harness chooses dependencies, B transports ID-only.
Dry modes only by default. Manual mode awaits separately authorized actors; no wake here.
"""
import pathlib,sys,time,json,secrets,sqlite3,subprocess,tempfile,hashlib,shutil
from worker import cli,create,loads
from contextlib import closing
ROOT=pathlib.Path(__file__).resolve().parent
PLAN={'C':('a',1,(), '17 + 26','43'),'D':('b',1,('C',),'45 - 13','32'),'E':('a',2,('C',),'12 + 19','31'),'Z':('a',3,('D','E'),'32 + 31','63')}
def main(mode):
 if mode not in ('--dry-run','--dry-fault','--dry-fault-e','--prepare-approved-manual'):raise RuntimeError('mode')
 d=pathlib.Path(tempfile.mkdtemp(prefix='fixture-b-host-')).resolve();owner=secrets.token_hex(24);keys={k:secrets.token_hex(24) for k in ('a','b')};sc={k:{'project':'fixture-goal','seat':'seat-'+k,'generation':1,'epoch':0} for k in keys}
 def own(k,op,**args):return cli(d,{'scope':sc[k],'cap':owner,'op':op,**args})
 cli(d,{'op':'init','scope':sc['a'],'owner':owner,'worker':keys['a']})
 with closing(sqlite3.connect(d/'b-host.sqlite3')) as c,c:c.execute('insert into authority values(?,?,?,?,?,0)',('fixture-goal','seat-b',1,0,hashlib.sha256(keys['b'].encode()).hexdigest()))
 for k in keys:create(d/f'auth-{k}.json',{'synthetic':True,'scope':sc[k],'cap':keys[k]})
 print(json.dumps({'fixture':str(d),'actors':{'a':3,'b':1},'prepared':True,'initial_ready_limit_s':120,'following_ready_limit_s':45,'actual_native_identity':False}),flush=True)
 actors={};sent={};done={};holds={};cursor={k:0 for k in keys};rows=[];stopped=set();start=time.monotonic();deadline=start+240;success=False;eligible_since={};facade=None;restart=None
 def host_rpc(op):
  facade.stdin.write(json.dumps({'op':op,'cap':owner})+'\n');facade.stdin.flush();out=json.loads(facade.stdout.readline());assert out['ok'];return out['result']
 def host_open():
  nonlocal facade
  facade=subprocess.Popen([sys.executable,'-B',str(ROOT/'host_daemon.py'),str(d/'b-host.sqlite3')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True);return host_rpc('open')
 def host_close():
  nonlocal facade
  if facade is None:return
  host_rpc('close');assert facade.wait(timeout=5)==0;facade=None
 def stop(k):
  if k not in stopped:
   own(k,'stop');stopped.add(k)
 def hold(s,why):
  if s not in done and s not in holds:
   holds[s]=why;k=PLAN[s][0];stop(k)
 def response(rid):
  with closing(sqlite3.connect((d/'b-host.sqlite3').as_uri()+'?mode=ro',uri=True)) as c:
   x=c.execute('select record from records where id=?',(rid,)).fetchone()
   return json.loads(x[0]) if x else None
 try:
  host_open()
  if mode!='--prepare-approved-manual':
   for k in keys:actors[k]=subprocess.Popen([sys.executable,'-B',str(ROOT/'goal_actor.py'),str(d),k,'dry-fault' if mode=='--dry-fault' else 'dry-fault-e' if mode=='--dry-fault-e' else 'dry'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  # Initial gate: both actors advertise readiness, no send before both ready.
  while not all((d/f'ready-{k}1.json').is_file() for k in keys):
   if time.monotonic()-start>=120:raise RuntimeError('initial readiness HOLD')
   time.sleep(.1)
  while time.monotonic()<deadline:
   # Owner side reads ID-only events; verified reply data is fetched separately.
   for k in keys:
    for e in own(k,'events',direction='owner',cursor=cursor[k])['events']:
     assert set(e)=={'cursor','event_id','kind','request_id'};cursor[k]=e['cursor']
     s=next((s for s,x in sent.items() if x['rid']==e['request_id']),None)
     if s is None:raise RuntimeError('unexpected event')
     if PLAN[s][0]!=k:raise RuntimeError('wrong seat')
     if e['kind']=='REPLY_COMMITTED':
      rec=response(e['request_id']);a,n,_,body,expected=PLAN[s];claimpath=d/f'claim-{a}{n}.json';donepath=d/f'done-{a}{n}.json'
      if not donepath.is_file():
       end=time.monotonic()+3
       while time.monotonic()<end and not donepath.is_file():time.sleep(.05)
      q=loads(claimpath);out=loads(donepath)
      if rec['state']!='REPLIED' or rec['reply']['body']!=expected or rec['reply']['id']!=out['reply_id'] or q['request_id']!=e['request_id'] or q['scope']!=sc[k] or q['attempt']!=1 or out['request_id']!=q['request_id']:
       hold(s,'reply correlation or answer HOLD');continue
      done[s]=True
      rows.append({'step':s,'seat':k,'round':n,'scope_match':True,'reply_match':True,'ready_to_ack_s':round(sent[s]['ack']-sent[s]['ready'],3),'ack_to_claim_s':round(q['claim_utc']-sent[s]['ack'],3),'claim_to_save_s':round(out['reply_utc']-q['claim_utc'],3),'ack_to_event_s':round(time.time()-sent[s]['ack'],3)})
     elif e['kind'] in ('DELIVERY_UNKNOWN','WORK_UNKNOWN'):hold(s,e['kind'])
   if 'C' in done and restart is None:
    oldpid=facade.pid;host_close();before=own('a','snapshot');assert before['host_lifecycle']==[1,0] and before['receipts']==1
    reopened=host_open();after=own('a','snapshot');assert facade.pid!=oldpid and after['host_lifecycle']==[2,1] and after['receipts']==1 and reopened['known_replies']==1
    restart={'closed_offline':True,'different_pid':True,'known_replies':1,'receipts_before_after':[1,1],'sessions':[1,2]}
   for s,(k,n,deps,body,_) in PLAN.items():
    if s in done or s in holds or s in sent or k in stopped:continue
    if not set(deps)<=set(done):continue
    eligible_since.setdefault(s,time.monotonic());ready=d/f'ready-{k}{n}.json'
    if not ready.is_file():
     if time.monotonic()-eligible_since[s] >= (120 if n==1 else 45):hold(s,'ready timeout')
     continue
    rid='req-'+s.lower()+'-'+secrets.token_hex(8)
    r=own(k,'send',id=rid,body=body,ttl=30)
    sent[s]={'rid':rid,'ack':time.time(),'mono':time.monotonic(),'ready':loads(ready)['ready_utc']}
    if r['delivery']!='SAVED':hold(s,'delivery unknown')
   for s,x in sent.items():
    if s in done or s in holds:continue
    k,n,*_=PLAN[s]
    if ((mode=='--dry-fault' and s=='D') or (mode=='--dry-fault-e' and s=='E')) and (d/f'claim-{k}{n}.json').is_file():hold(s,'synthetic actor fault')
    elif time.monotonic()-x['mono']>=35:hold(s,'reply timeout')
   if set(done)==set(PLAN):success=True;break
   if (('D' in holds and 'E' in done) or ('E' in holds and 'D' in done)) and 'Z' not in sent:break
   if 'C' in holds:break
   time.sleep(.1)
  snap=own('a','snapshot')
  for k in keys:stop(k)
  host_close();after_close=own('a','snapshot');assert after_close['host_lifecycle']==[2,0]
  summary={'restart':restart,'host_offline_after_stop':True,'passed':len(done),'planned':4,'completed':sorted(done),'sent':sorted(sent),'holds':holds,'rows':rows,'receipts':snap['receipts'],'root_next_commands':0,'owner_next_commands':0,'extra_emit':0,'project_open':True,'formal_owner_acceptance':0,'actual_native_identity':False,'mode':mode}
  if mode=='--dry-run':assert success and len(sent)==4 and snap['receipts']==4
  if mode=='--dry-fault':assert set(done)=={'C','E'} and 'D' in holds and 'Z' not in sent and snap['receipts']==3
  if mode=='--dry-fault-e':assert set(done)=={'C','D'} and 'E' in holds and 'Z' not in sent and snap['receipts']==3
  if mode=='--prepare-approved-manual' and not success:raise RuntimeError('native attempt incomplete HOLD')
  success=True;print(json.dumps(summary),flush=True)
 finally:
  for k in keys:
   try:stop(k)
   except Exception:pass
  if facade is not None:
   try:host_close()
   except Exception:facade.terminate();facade.wait(timeout=5)
  for p in actors.values():
   if p.poll() is None:p.terminate()
   p.wait(timeout=5)
  if success and mode!='--prepare-approved-manual' and d.resolve()==d and d.name.startswith('fixture-b-host-'):shutil.rmtree(d)
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)==2 else '--dry-run')
