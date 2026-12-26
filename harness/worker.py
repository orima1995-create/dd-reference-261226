"""Fixture-only actor wrapper; caller is responsible for actual runtime identity."""
import pathlib,json,sys,subprocess,time,hashlib
ROOT=pathlib.Path(__file__).resolve().parent

def loads(p):return json.loads(p.read_text(encoding='utf8'))
def create(p,obj):
 with p.open('x',encoding='utf8') as f:json.dump(obj,f,separators=(',',':'))
def cli(d,payload):
 r=subprocess.run([sys.executable,'-B',str(ROOT/'host_cli.py'),str(d/'b-host.sqlite3')],input=json.dumps(payload),text=True,capture_output=True,timeout=15)
 out=json.loads(r.stdout)
 if r.returncode or out.get('ok') is not True:raise RuntimeError('fixture command refused; stop without retry')
 return out['result']
def scope(d):
 if not d.name.startswith('fixture-b-host-') or d.is_symlink() or d.resolve()!=d:raise RuntimeError('fixture path')
 a=loads(d/'worker-auth.json')
 if a.get('synthetic') is not True or set(a)!={'synthetic','scope','cap'}:raise RuntimeError('synthetic scope only')
 return a

def take(d,n):
 if n not in (1,2):raise RuntimeError('bounded rounds')
 a=scope(d);base={'cap':a['cap'],'scope':a['scope']}
 if n==2 and not (d/'worker-done1.json').is_file():raise RuntimeError('previous round unconfirmed')
 create(d/f'worker-ready{n}.json',{'round':n,'ready_utc':time.time()})
 h=cli(d,{**base,'op':'next','wait':10})['hint']
 if not h:raise RuntimeError('finite wait timed out')
 rid=h['request_id'];r=cli(d,{**base,'op':'claim','id':rid,'hint':h,'lease':30})
 if r['request_id']!=rid or r['scope']!=a['scope'] or r['attempt']!=1:raise RuntimeError('claim mismatch')
 create(d/f'worker-claim{n}.json',{'request_id':rid,'attempt':r['attempt'],'scope':r['scope'],'claim_utc':time.time(),'lease_until':r['lease_until']})
 return {'round':n,'request_id':rid,'body':r['body']}
def reply(d,n,answer):
 a=scope(d);r=loads(d/f'worker-claim{n}.json');rid=r['request_id']
 if r['scope']!=a['scope'] or r['attempt']!=1 or not answer.isdecimal():raise RuntimeError('correlation or answer refused')
 result=cli(d,{'cap':a['cap'],'scope':a['scope'],'op':'reply','id':rid,'reply_id':'reply-'+rid,'attempt':r['attempt'],'body':answer})
 if result.get('stored') is not True or result.get('duplicate') is not False:raise RuntimeError('reply not a new commit')
 create(d/f'worker-done{n}.json',{'request_id':rid,'reply_id':'reply-'+rid,'attempt':r['attempt'],'reply_utc':time.time()});return result
if __name__=='__main__':
 try:
  d=pathlib.Path(sys.argv[1]).absolute();mode=sys.argv[2];n=int(sys.argv[3]);out=take(d,n) if mode=='take' and len(sys.argv)==4 else reply(d,n,sys.argv[4]) if mode=='reply' and len(sys.argv)==5 else None
  if out is None:raise RuntimeError('command')
  print(json.dumps(out,ensure_ascii=True))
 except (RuntimeError,ValueError,OSError,KeyError,subprocess.TimeoutExpired):print(json.dumps({'status':'HOLD_NO_RETRY'}));sys.exit(2)
