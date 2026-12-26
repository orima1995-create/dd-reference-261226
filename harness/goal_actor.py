"""Synthetic actor adapter. Actual native identity is outside this file."""
import pathlib,sys,time,json,re
from worker import cli,loads,create
COUNTS={'a':3,'b':1}
def auth(d,lane):
 if d.resolve()!=d or not d.name.startswith('fixture-b-host-') or lane not in COUNTS:raise RuntimeError('fixture scope')
 p=loads(d/f'auth-{lane}.json')
 if p.get('synthetic') is not True or p['scope']['seat']!='seat-'+lane:raise RuntimeError('fixture auth')
 return {'scope':p['scope'],'cap':p['cap']}
def take(d,lane,n):
 if type(n) is not int or not 1<=n<=COUNTS[lane]:raise RuntimeError('round')
 b=auth(d,lane)
 if n>1 and not (d/f'done-{lane}{n-1}.json').is_file():raise RuntimeError('prior round not confirmed')
 create(d/f'ready-{lane}{n}.json',{'ready_utc':time.time()})
 limit=time.monotonic()+(120 if n==1 else 45)
 while time.monotonic()<limit:
  left=max(0,int(limit-time.monotonic()))
  h=cli(d,{**b,'op':'next','wait':min(10,left)})['hint']
  if h:break
  if left==0:raise RuntimeError('finite timeout')
 else:raise RuntimeError('finite timeout')
 q=cli(d,{**b,'op':'claim','id':h['request_id'],'hint':h,'lease':30})
 if q['scope']!=b['scope'] or q['request_id']!=h['request_id'] or q['attempt']!=1:raise RuntimeError('claim mismatch')
 create(d/f'claim-{lane}{n}.json',{'request_id':q['request_id'],'scope':q['scope'],'attempt':1,'claim_utc':time.time(),'lease_until':q['lease_until']})
 return {'request_id':q['request_id'],'body':q['body']}
def reply(d,lane,n,answer):
 if not isinstance(answer,str) or not answer.isdecimal():raise RuntimeError('answer')
 b=auth(d,lane);q=loads(d/f'claim-{lane}{n}.json');rid=q['request_id']
 if q['scope']!=b['scope'] or q['attempt']!=1:raise RuntimeError('correlation')
 z=cli(d,{**b,'op':'reply','id':rid,'reply_id':'reply-'+rid,'attempt':1,'body':answer})
 if z!={'stored':True,'duplicate':False}:raise RuntimeError('duplicate')
 create(d/f'done-{lane}{n}.json',{'request_id':rid,'reply_id':'reply-'+rid,'reply_utc':time.time()})
 return z
def dry(d,lane,fault=False):
 for n in range(1,COUNTS[lane]+1):
  q=take(d,lane,n)
  if fault=='dry-fault' and lane=='b':return
  if fault=='dry-fault-e' and lane=='a' and n==2:return
  m=re.fullmatch(r'(\d+) ([+-]) (\d+)',q['body']);assert m;x,op,y=m.groups();ans=int(x)+int(y) if op=='+' else int(x)-int(y)
  reply(d,lane,n,str(ans))
if __name__=='__main__':
 try:
  d=pathlib.Path(sys.argv[1]).resolve();lane=sys.argv[2];mode=sys.argv[3]
  if mode in ('dry','dry-fault','dry-fault-e'):dry(d,lane,mode)
  elif mode=='take':print(json.dumps(take(d,lane,int(sys.argv[4]))))
  elif mode=='reply':print(json.dumps(reply(d,lane,int(sys.argv[4]),sys.argv[5])))
  else:raise RuntimeError('command')
 except (RuntimeError,ValueError,OSError,KeyError):print('HOLD_NO_RETRY');sys.exit(2)
