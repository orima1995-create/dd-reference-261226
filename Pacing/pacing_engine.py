"""Append-only metadata pacing. No collectors, real quota API, body, key or actor activation.
Caller owns a separate pacing-only SQLite store and event-source trust.
Manual remaining values are observations, never official API readings.
"""
import sqlite3, re, math, json
from collections import Counter
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}\Z')
TASKS={'research','implementation','design','audit','coordination','other'}
DIFFICULTIES={'light','normal','deep'}
MODES={'single','direct','harness','duty2','all6'}
KINDS={'wake','rearm','empty_rearm','request','reply','roundtrip','turn','work_launch','work_start','work_end','result_saved','parent_read','retry','rework','first_correction','owner_accept','independent_pass','limit_hit','stop','boundary_alert'}
ACTOR_REQUIRED={'wake','rearm','empty_rearm','request','reply','roundtrip','turn','work_launch','work_start','work_end','result_saved','retry','rework','first_correction','independent_pass'}
REF_REQUIRED={'request','reply','roundtrip','result_saved','parent_read','rework','first_correction','owner_accept','independent_pass'}
COUNT_FIELDS={'wake_count':'wake','rearm_count':'rearm','rearm_empty':'empty_rearm','turns':'turn','work_launches':'work_launch','retries':'retry','rework':'rework','first_corrections':'first_correction','accepted':'owner_accept','independent_pass':'independent_pass'}
METRICS=list(COUNT_FIELDS)+['roundtrips','result_chars_total','parent_input_chars','pass_count','fail_count','hold_count','seats_used','max_concurrent','wall_seconds','activity','activity_per_pass','parent_load_ratio','empty_rearm_ratio','dot_daily_limit_hit']
TABLES={'pacing_cases','pacing_events','pacing_captures','pacing_results','pacing_anchors','pacing_conflicts'}
def _id(x):
 if type(x) is not str or not ID.fullmatch(x):raise ValueError('opaque id required')
 return x
def _num(x):
 if type(x) not in (int,float) or not math.isfinite(x):raise ValueError('finite numeric required')
 return x
def _interval(a,b):
 if _num(a)<0 or _num(b)<=a:raise ValueError('invalid UTC window')
def _case(c,k):
 x=c.execute('SELECT case_id,project_id,task_kind,difficulty,reset_id,mode FROM pacing_cases WHERE case_id=?',(_id(k),)).fetchone()
 if x is None:raise ValueError('unknown case')
 return tuple(x)
def initialize(c):
 existing={x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
 if existing-TABLES:raise ValueError('separate pacing-only store required')
 with c:
  c.execute('PRAGMA foreign_keys=ON')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_cases(case_id TEXT PRIMARY KEY,project_id TEXT NOT NULL,task_kind TEXT NOT NULL,difficulty TEXT NOT NULL,reset_id TEXT NOT NULL,mode TEXT NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_events(event_id TEXT PRIMARY KEY,case_id TEXT NOT NULL REFERENCES pacing_cases(case_id),kind TEXT NOT NULL,event_time REAL NOT NULL,actor TEXT,ref TEXT,chars INTEGER,ok INTEGER)')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_captures(case_id TEXT NOT NULL REFERENCES pacing_cases(case_id),start REAL NOT NULL,end REAL NOT NULL,reset_id TEXT NOT NULL,status TEXT NOT NULL,source TEXT NOT NULL,PRIMARY KEY(case_id,start,end))')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_results(event_id TEXT PRIMARY KEY,case_id TEXT NOT NULL REFERENCES pacing_cases(case_id),outcome TEXT NOT NULL,event_time REAL NOT NULL,result_id TEXT NOT NULL,UNIQUE(case_id,result_id))')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_anchors(anchor_id TEXT PRIMARY KEY,reset_id TEXT NOT NULL,observed REAL NOT NULL,value REAL NOT NULL,resolution REAL,unit TEXT NOT NULL,external TEXT NOT NULL,window_kind TEXT NOT NULL,reset_at REAL)')
  c.execute('CREATE TABLE IF NOT EXISTS pacing_conflicts(case_id TEXT NOT NULL,conflict_id TEXT NOT NULL,PRIMARY KEY(case_id,conflict_id))')
  for tab in sorted(TABLES):
   for op in ('UPDATE','DELETE'):
    c.execute(f"CREATE TRIGGER IF NOT EXISTS {tab}_{op.lower()} BEFORE {op} ON {tab} BEGIN SELECT RAISE(ABORT,'append-only pacing'); END")
def _append(c,table,keys,vals):
 # API does not write any caller-supplied table/SQL names.
 if table not in TABLES:raise ValueError('table')
 with c:
  old=c.execute(f"SELECT * FROM {table} WHERE "+' AND '.join(k+'=?' for k in keys),vals[:len(keys)]).fetchone()
  if old is not None:
   if tuple(old)!=vals:raise ValueError('conflicting id; capture requires review')
   return False
  try:c.execute(f"INSERT INTO {table} VALUES("+','.join('?' for _ in vals)+')',vals)
  except sqlite3.IntegrityError as exc:raise ValueError('conflicting logical identity') from exc
  return True
def append_case(c,case_id,project_id,task_kind,difficulty,reset_id,*,mode='single'):
 if task_kind not in TASKS or difficulty not in DIFFICULTIES or mode not in MODES:raise ValueError('category required')
 return _append(c,'pacing_cases',('case_id',),(_id(case_id),_id(project_id),task_kind,difficulty,_id(reset_id),mode))
def _conflict(c,case,event_id,other=None):
 with c:c.executemany('INSERT OR IGNORE INTO pacing_conflicts VALUES(?,?)',[(x,event_id) for x in {case,other or case}])
def append_event(c,event_id,case_id,kind,time_utc,actor=None,ref=None,*,chars=None,ok=None):
 _case(c,case_id)
 if kind=='rearm_empty':kind='empty_rearm'
 if kind not in KINDS or _num(time_utc)<0:raise ValueError('event kind/time')
 if (kind in ACTOR_REQUIRED and actor is None) or (kind=='owner_accept' and actor is not None) or (kind in REF_REQUIRED and ref is None):raise ValueError('event correlation')
 if actor is not None:_id(actor)
 if ref is not None:_id(ref)
 if chars is not None and (kind not in ('result_saved','parent_read') or type(chars) is not int or not 0<=chars<=10**8):raise ValueError('character count only')
 if ok is not None and type(ok) is not bool:raise ValueError('boolean outcome')
 cross=c.execute('SELECT case_id FROM pacing_results WHERE event_id=?',(_id(event_id),)).fetchone()
 if cross:
  _conflict(c,case_id,event_id,cross[0]);raise ValueError('event id already used')
 vals=(_id(event_id),case_id,kind,time_utc,actor,ref,chars,None if ok is None else int(ok))
 old=c.execute('SELECT * FROM pacing_events WHERE event_id=?',(event_id,)).fetchone()
 if old is not None and tuple(old)!=vals:
  _conflict(c,case_id,event_id,old[1]);raise ValueError('conflicting event id')
 return _append(c,'pacing_events',('event_id',),vals)
def append_capture(c,case_id,start,end,reset_id,status,*,source='SYNTHETIC_FIXTURE'):
 x=_case(c,case_id);_interval(start,end)
 if status not in ('COMPLETE','UNKNOWN') or source not in ('SYNTHETIC_FIXTURE','RECORDED_METADATA'):raise ValueError('capture scope')
 marker='capture:'+str(start)+':'+str(end)
 if reset_id!=x[4]:_conflict(c,case_id,marker);raise ValueError('capture reset conflict')
 old=c.execute('SELECT * FROM pacing_captures WHERE case_id=? AND start=? AND end=?',(case_id,start,end)).fetchone()
 vals=(case_id,start,end,reset_id,status,source)
 if old is not None and tuple(old)!=vals:
  _conflict(c,case_id,marker);raise ValueError('capture metadata conflict')
 if old is None and c.execute('SELECT 1 FROM pacing_captures WHERE case_id=? AND start<? AND end>?',(case_id,end,start)).fetchone():
  _conflict(c,case_id,marker);raise ValueError('capture windows overlap')
 return _append(c,'pacing_captures',('case_id','start','end'),vals)
def append_result(c,event_id,case_id,outcome,time_utc,result_id):
 _case(c,case_id)
 if outcome not in ('pass','fail','hold') or _num(time_utc)<0:raise ValueError('result outcome')
 cross=c.execute('SELECT case_id FROM pacing_events WHERE event_id=?',(_id(event_id),)).fetchone()
 if cross:
  _conflict(c,case_id,event_id,cross[0]);raise ValueError('event id already used')
 vals=(_id(event_id),case_id,outcome,time_utc,_id(result_id))
 old=c.execute('SELECT * FROM pacing_results WHERE event_id=? OR (case_id=? AND result_id=?)',(event_id,case_id,result_id)).fetchone()
 if old is not None and tuple(old)!=vals:
  _conflict(c,case_id,event_id,old[1]);raise ValueError('conflicting result identity')
 return _append(c,'pacing_results',('event_id',),vals)
def append_outcome(c,case_id,outcome,time_utc):
 # Convenience: one explicit whole-case result. Never inferred from accepted reply.
 return append_result(c,'outcome:'+case_id,case_id,outcome,time_utc,'case-result')
def append_anchor(c,anchor_id,reset_id,time_utc,value,resolution,unit,external,*,window_kind="other",reset_at=None):
 if _num(time_utc)<0 or _num(value)<0 or unit not in ('percent','count') or (unit=='percent' and value>100) or external not in ('NONE_DECLARED','UNKNOWN','PRESENT'):raise ValueError('manual display metadata')
 if resolution is not None and _num(resolution)<=0:raise ValueError('display resolution')
 if window_kind not in ('h5','week','other') or (reset_at is not None and _num(reset_at)<=time_utc):raise ValueError('manual reset horizon')
 return _append(c,'pacing_anchors',('anchor_id',),(_id(anchor_id),_id(reset_id),time_utc,value,resolution,unit,external,window_kind,reset_at))
def anchor_comparison(c,before,after):
 def get(x):
  r=c.execute('SELECT * FROM pacing_anchors WHERE anchor_id=?',(_id(x),)).fetchone()
  return None if not r else dict(zip(('anchor_id','reset_id','observed','value','resolution','unit','external','window_kind','reset_at'),r))
 a,b=get(before),get(after)
 out={'status':'UNKNOWN','display_delta_bounds':None,'official_usage':None,'before':a,'after':b,'reason':'missing, reset, resolution, external use or time mismatch','source':'MANUAL_DISPLAY_ONLY','case_attribution':False}
 if a is None or b is None or a['reset_id']!=b['reset_id'] or a['unit']!=b['unit'] or a['window_kind']!=b['window_kind'] or a['reset_at']!=b['reset_at'] or a['observed']>=b['observed'] or (a['window_kind']!='other' and a['reset_at'] is None) or any(x['external']!='NONE_DECLARED' or x['resolution'] is None for x in (a,b)):return out
 delta=a['value']-b['value'];width=a['resolution']+b['resolution']
 if delta<0 or delta<=max(a['resolution'],b['resolution']):return {**out,'reason':'within display resolution or display increase'}
 return {**out,'status':'MANUAL_DISPLAY_DELTA','display_delta_bounds':[max(0,delta-width),delta+width],'reason':'conservative display-change range, not attributed or official usage'}
def _rows(c,case,start,end):
 return [tuple(r) for r in c.execute('SELECT event_id,kind,event_time,actor,ref,chars,ok FROM pacing_events WHERE case_id=? AND event_time>=? AND event_time<? ORDER BY event_time,event_id',(case,start,end))]
def _metrics(events,results,start,end):
 count=Counter(r[1] for r in events); m={k:count[v] for k,v in COUNT_FIELDS.items()}
 # Distinct outcomes and approvals independent; duplicate logical reference is not another result.
 for k,kind in [('accepted','owner_accept'),('independent_pass','independent_pass')]:
  vals=[r[4] for r in events if r[1]==kind];m[k]=len(set(vals))
 # Explicit roundtrip observations or matched request+reply, never double count the same ref.
 req={};rep={};trip=set();pair_ok=True
 for eid,kind,ts,act,ref,chars,ok in events:
  if kind in ('request','reply'):
   d=req if kind=='request' else rep
   if ref in d:pair_ok=False
   d[ref]=(ts,act)
  elif kind=='roundtrip':trip.add(ref)
 for ref,(ts,a) in rep.items():
  if ref not in req or req[ref][0]>ts or req[ref][1]!=a:pair_ok=False
  else:trip.add(ref)
 m['roundtrips']=len(trip) if pair_ok else None
 running=set();peak=0;actors=set();concurrency_ok=True
 for _,kind,ts,a,_,_,_ in events:
  if a is not None:actors.add(a)
  if kind=='work_start':
   if a in running:concurrency_ok=False
   running.add(a);peak=max(peak,len(running))
  elif kind=='work_end':
   if a not in running:concurrency_ok=False
   running.discard(a)
 m['seats_used']=len(actors);m['max_concurrent']=peak if concurrency_ok and not running and (not actors or count['work_start']>0) else None
 for k,kind in [('result_chars_total','result_saved'),('parent_input_chars','parent_read')]:
  vals=[r[5] for r in events if r[1]==kind];m[k]=sum(vals) if all(x is not None for x in vals) else None
 rc=Counter(r[0] for r in results)
 m.update(pass_count=rc['pass'],fail_count=rc['fail'],hold_count=rc['hold'],wall_seconds=end-start,dot_daily_limit_hit=bool(count['limit_hit']))
 m['activity']=None if m['roundtrips'] is None else m['wake_count']+m['roundtrips']+m['rearm_empty']
 m['activity_per_pass']=m['activity']/m['pass_count'] if m['activity'] is not None and m['pass_count'] else None
 a,b=m['parent_input_chars'],m['result_chars_total'];m['parent_load_ratio']=a/(a+b) if a is not None and b is not None and a+b>0 else None
 m['empty_rearm_ratio']=m['rearm_empty']/m['rearm_count'] if m['rearm_count'] and m['rearm_empty']<=m['rearm_count'] else None
 return m
def _base(status,reason):
 return {'status':status,'reasons':[reason],'actions':[],'auto_stop':False,'auto_complete':False,'preserve_independent_review':True,'preserve_deep_reasoning':True,'official_remaining':None,'inference_tokens':None}
def report(c,case_id,start,end):
 x=_case(c,case_id);_interval(start,end)
 cap=c.execute('SELECT status,source,reset_id FROM pacing_captures WHERE case_id=? AND start=? AND end=?',(case_id,start,end)).fetchone()
 meta=dict(zip(('case_id','project_id','task_kind','difficulty','reset_id','mode'),x));meta.update(start=start,end=end)
 ev=_rows(c,case_id,start,end);results=list(c.execute('SELECT outcome,result_id FROM pacing_results WHERE case_id=? AND event_time>=? AND event_time<?',(case_id,start,end)))
 if not cap or cap[0]!='COMPLETE' or cap[2]!=x[4] or c.execute('SELECT 1 FROM pacing_conflicts WHERE case_id=?',(case_id,)).fetchone():
  k=Counter(e[1] for e in ev);r=Counter(x[0] for x in results)
  out={**_base('UNKNOWN','capture incomplete or mismatched'),'metrics':dict.fromkeys(METRICS),'observed_retained':{'event_rows':len(ev),'pass_count':r['pass'],'fail_count':r['fail'],'hold_count':r['hold'],'limit_hit_events':k['limit_hit'],'boundary_alert_events':k['boundary_alert'],'is_complete':False},'provenance':{**meta,'capture':'UNKNOWN'}}
  if k['limit_hit'] or k['boundary_alert']:out['actions']=['review recorded boundary alert; owner decides STOP']
  return out
 m=_metrics(ev,results,start,end);out=_base('UNKNOWN','no matched baseline')
 out.update(metrics=m,provenance={**meta,'capture':'COMPLETE','source':cap[1],'case_count':1})
 reasons=[];status='UNKNOWN';actions=[]
 def flag(level,r,a):
  nonlocal status
  rank={'UNKNOWN':0,'YELLOW':1,'RED':2}
  if rank[level]>rank[status]:status=level
  reasons.append(r);actions.append(a)
 stop=min((r[2] for r in ev if r[1]=='stop'),default=None)
 if stop is not None and any(r[1] in ('wake','rearm','request','work_launch') and r[2]>stop for r in ev):flag('RED','new activity after recorded stop','review operation; no automatic restart')
 if any(r[1]=='boundary_alert' for r in ev) or m['dot_daily_limit_hit']:flag('RED','boundary alert or daily limit observed','reduce new work; owner decides STOP')
 if m['activity'] and m['pass_count']==0 and m['fail_count']+m['hold_count']>0:flag('RED','activity with no passed result','review failed/held work, preserve independent check')
 total=m['pass_count']+m['fail_count']+m['hold_count']
 if total and m['fail_count']/total>0.2:flag('RED','failure proportion above 20%','review failed cases before new work')
 z=m['empty_rearm_ratio']
 if z is not None and z>=0.8:flag('RED','empty rearm >=80%','reduce new wakes; investigate')
 elif z is not None and z>=0.5:flag('YELLOW','empty rearm >=50%','reduce empty rearm')
 if m['parent_load_ratio'] is not None and m['parent_load_ratio']>0.5:flag('YELLOW','parent character ratio >50%','use concise summary and pointers, preserve originals')
 if m['first_corrections']>3:out['correction_streak_candidate']=True
 if reasons:out.update(status=status,reasons=reasons,actions=actions)
 return out
def compare(cur,base):
 out=_base('UNKNOWN','not comparable or sample insufficient')
 p,q=cur.get('provenance',{}),base.get('provenance',{});m,n=cur.get('metrics',{}),base.get('metrics',{})
 if any(p.get(k) is None or p.get(k)!=q.get(k) for k in ('project_id','task_kind','difficulty','reset_id','mode','source')) or p.get('capture')!='COMPLETE' or q.get('capture')!='COMPLETE':return out
 try:
  _interval(p['start'],p['end']);_interval(q['start'],q['end'])
  if p['end']-p['start']!=q['end']-q['start'] or max(p['start'],q['start'])<min(p['end'],q['end']):return out
  if any(type(x.get('pass_count')) is not int or x['pass_count']<20 or x.get('activity_per_pass') is None or _num(x['activity_per_pass'])<0 for x in (m,n)) or not n['activity_per_pass']:return out
 except (KeyError,TypeError,ValueError):return out
 factor=m['activity_per_pass']/n['activity_per_pass'];status='RED' if factor>1.5 else 'YELLOW' if factor>1.2 else 'GREEN'
 if cur.get('status') in ('RED','YELLOW') and {'GREEN':0,'YELLOW':1,'RED':2}[cur['status']]>{'GREEN':0,'YELLOW':1,'RED':2}[status]:status=cur['status']
 return {**out,'status':status,'factor':factor,'reasons':['provisional matched activity/pass comparison',*cur.get('reasons',[])],'actions':['reduce new work; preserve deep reasoning and independent review'] if status=='RED' else ['review decomposition and parent load'] if status=='YELLOW' else ['continue observed work; retain review']}
def daily_summary(c,start,end,*,project_id):
 _interval(start,end);_id(project_id)
 caps=list(c.execute('SELECT c.case_id,c.start,c.end FROM pacing_captures c JOIN pacing_cases k ON k.case_id=c.case_id WHERE k.project_id=? AND c.start>=? AND c.end<=? ORDER BY c.start,c.case_id',(project_id,start,end)))
 reports=[report(c,*tuple(x)) for x in caps]
 obs=Counter(dict(c.execute("SELECT e.kind,count(*) FROM pacing_events e JOIN pacing_cases k ON k.case_id=e.case_id WHERE k.project_id=? AND e.event_time>=? AND e.event_time<? GROUP BY e.kind",(project_id,start,end))))
 rc=Counter(dict(c.execute("SELECT r.outcome,count(*) FROM pacing_results r JOIN pacing_cases k ON k.case_id=r.case_id WHERE k.project_id=? AND r.event_time>=? AND r.event_time<? GROUP BY r.outcome",(project_id,start,end))))
 retained={'event_rows':sum(obs.values()),'pass_count':rc['pass'],'fail_count':rc['fail'],'hold_count':rc['hold'],'limit_hit_events':obs['limit_hit'],'boundary_alert_events':obs['boundary_alert'],'is_complete':False}
 advice=['review recorded boundary alert or daily limit; restrict new work, owner decides STOP'] if obs['limit_hit'] or obs['boundary_alert'] else []
 uncovered=c.execute('''SELECT 1 FROM (SELECT case_id,event_time FROM pacing_events UNION ALL SELECT case_id,event_time FROM pacing_results) e JOIN pacing_cases k ON k.case_id=e.case_id WHERE k.project_id=? AND e.event_time>=? AND e.event_time<? AND NOT EXISTS (SELECT 1 FROM pacing_captures c WHERE c.case_id=e.case_id AND c.start>=? AND c.end<=? AND c.start<=e.event_time AND c.end>e.event_time AND c.status='COMPLETE') LIMIT 1''',(project_id,start,end,start,end)).fetchone()
 if uncovered or not reports or any(r['provenance']['capture']!='COMPLETE' for r in reports):return {**_base('UNKNOWN','no complete case coverage'),'metrics':dict.fromkeys(METRICS),'observed_retained':retained,'actions':advice,'provenance':{'project_id':project_id,'start':start,'end':end,'capture':'UNKNOWN'}}
 # Counts add, ratios recompute; concurrency cannot be inferred from overlapping case maxima.
 m={}
 for k in METRICS:
  if k in ('activity_per_pass','parent_load_ratio','empty_rearm_ratio','max_concurrent','seats_used','wall_seconds','dot_daily_limit_hit'):continue
  vals=[r['metrics'][k] for r in reports];m[k]=sum(vals) if all(x is not None for x in vals) else None
 m['wall_seconds']=end-start;m['max_concurrent']=None;m['seats_used']=None
 m['dot_daily_limit_hit']=any(r['metrics']['dot_daily_limit_hit'] for r in reports)
 a,b=m['parent_input_chars'],m['result_chars_total'];m['parent_load_ratio']=a/(a+b) if a is not None and b is not None and a+b else None
 m['activity_per_pass']=m['activity']/m['pass_count'] if m['activity'] is not None and m['pass_count'] else None
 m['empty_rearm_ratio']=m['rearm_empty']/m['rearm_count'] if m['rearm_empty'] is not None and m['rearm_count'] and m['rearm_empty']<=m['rearm_count'] else None
 return {**_base('UNKNOWN','case windows only, total account coverage unobserved'),'metrics':m,'observed_retained':retained,'actions':advice,'provenance':{'project_id':project_id,'start':start,'end':end,'capture':'CASE_WINDOWS_ONLY','case_count':len(reports),'resets':sorted({r['provenance']['reset_id'] for r in reports})}}

def matched_baseline(c,case_id,start,end):
 """Previous 7 days, same category/mode/reset/provenance/duration, non-overlapping complete cases.
 Calibration minimum three different prior cases. Advisory baseline, not official quota."""
 cur=report(c,case_id,start,end);p=cur['provenance'];none={**_base('UNKNOWN','baseline needs three matched prior cases'),'metrics':dict.fromkeys(METRICS),'provenance':{**p,'case_count':0,'capture':'UNKNOWN'}}
 if p['capture']!='COMPLETE':return none
 rows=c.execute("""SELECT q.case_id,q.start,q.end FROM pacing_captures q JOIN pacing_cases k ON k.case_id=q.case_id
 WHERE q.case_id<>? AND q.start>=? AND q.end<=? AND q.end-q.start=? AND q.status='COMPLETE' AND q.source=? AND k.project_id=? AND k.task_kind=? AND k.difficulty=? AND k.mode=? AND k.reset_id=? ORDER BY q.start,q.case_id""",(case_id,max(0,start-604800),start,end-start,p['source'],p['project_id'],p['task_kind'],p['difficulty'],p['mode'],p['reset_id']))
 reports=[report(c,*tuple(r)) for r in rows]
 if len({r['provenance']['case_id'] for r in reports})<3 or any(r['provenance']['capture']!='COMPLETE' for r in reports):return none
 # No overlap allowed; never silently discard overlapping observations.
 if any(a['provenance']['end']>b['provenance']['start'] for a,b in zip(reports,reports[1:])):return none
 activity=[r['metrics']['activity'] for r in reports];passed=sum(r['metrics']['pass_count'] for r in reports)
 if not passed or any(x is None for x in activity):return none
 return {**_base('UNKNOWN','matched historical provisional baseline'),'metrics':{**dict.fromkeys(METRICS),'activity':sum(activity),'pass_count':passed,'activity_per_pass':sum(activity)/passed},'provenance':{**p,'capture':'COMPLETE','case_count':len(reports),'baseline_start':reports[0]['provenance']['start'],'baseline_end':reports[-1]['provenance']['end'],'calibration':'PROVISIONAL_3_CASES','latest_first_corrections':reports[-1]['metrics']['first_corrections']}}
def pacing_vs_7day(c,case_id,start,end):
 cur=report(c,case_id,start,end);b=matched_baseline(c,case_id,start,end);m=cur['metrics'];n=b['metrics']
 if b['provenance']['capture']!='COMPLETE' or m['activity_per_pass'] is None or not n['activity_per_pass']:
  return cur
 factor=m['activity_per_pass']/n['activity_per_pass'];level='RED' if factor>1.5 else 'YELLOW' if factor>1.2 else 'GREEN'
 rank={'UNKNOWN':0,'GREEN':1,'YELLOW':2,'RED':3}
 if level=='GREEN' and (not 1<=m['seats_used']<=2 or m['first_corrections']>2 or (m['rearm_count'] and (m['empty_rearm_ratio'] is None or m['empty_rearm_ratio']>=0.5))):level='UNKNOWN'
 if m['first_corrections']>3 and b['provenance']['latest_first_corrections']>3 and rank[level]<rank['YELLOW']:level='YELLOW'
 if rank[cur['status']]>rank[level]:level=cur['status']
 return {**cur,'status':level,'factor':factor,'baseline':b,'reasons':[*cur['reasons'],'provisional 7day matched comparison'],'actions':[*cur['actions'],('reduce new work; preserve deep reasoning and review' if level=='RED' else 'review decomposition' if level=='YELLOW' else 'retain independent review')]}
