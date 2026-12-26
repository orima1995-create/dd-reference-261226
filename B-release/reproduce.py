"""Local synthetic reproduction, not a service launcher or native-agent adapter."""
import hashlib,json,pathlib,re,shutil,sqlite3,subprocess,sys,tempfile,time
ROOT=pathlib.Path(__file__).resolve().parent
ENGINE=('direct_core.py','host_cli.py','host_daemon.py')
TESTS=(('test_local_host.py',11),('test_history.py',3),('test_restart.py',4),('test_offline.py',1),('test_approval.py',6),('test_approval_scope.py',1))
HARNESS=('goal_actor.py','goal_driver.py','worker.py')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def main():
 if sys.version_info<(3,12):raise RuntimeError('Python 3.12+ required for this reproducibility recipe')
 manifest=json.loads((ROOT/'STAGING_SHA256.json').read_text(encoding='utf8'))
 if not all((ROOT/k).is_file() and sha(ROOT/k)==v for k,v in manifest.items()):raise RuntimeError('staging source mismatch')
 with sqlite3.connect(':memory:') as c:
  assert c.execute('select json_extract(?,?)',(json.dumps({'x':1}),'$.x')).fetchone()[0]==1
 results=[]
 with tempfile.TemporaryDirectory(prefix='b-reproduction-') as raw:
  d=pathlib.Path(raw)
  for group,names in [('engine',ENGINE),('tests',[x[0] for x in TESTS]),('harness',HARNESS)]:
   for name in names:shutil.copyfile(ROOT/group/name,d/name)
  def call(args,timeout):
   t=time.monotonic();r=subprocess.run([sys.executable,'-B',*args],cwd=d,capture_output=True,text=True,timeout=timeout)
   return r,round(time.monotonic()-t,3)
  for name,expected in TESTS:
   r,elapsed=call([name],60);m=re.search(r'Ran (\d+) tests?',r.stderr+r.stdout);count=int(m.group(1)) if m else None
   ok=r.returncode==0 and count==expected
   results.append({'test':name,'passed':count if ok else None,'planned':expected,'exit':r.returncode,'seconds':elapsed,'ok':ok})
   if not ok:raise RuntimeError('synthetic unit suite failed: '+name+' (raw output deliberately omitted)')
  for mode,expected,sent in [('--dry-run',4,['C','D','E','Z']),('--dry-fault',2,['C','D','E']),('--dry-fault-e',2,['C','D','E'])]:
   r,elapsed=call(['goal_driver.py',mode],250);s=None
   for line in r.stdout.splitlines():
    try:x=json.loads(line)
    except ValueError:continue
    if isinstance(x,dict) and 'planned' in x:s=x
   ok=bool(r.returncode==0 and s and s['passed']==expected and s['planned']==4 and s['sent']==sent and s['receipts']==len(sent) and s['actual_native_identity'] is False and s['host_offline_after_stop'] and s['restart']['different_pid'] and s['restart']['sessions']==[1,2] and s['restart']['receipts_before_after']==[1,1] and s['extra_emit']==0)
   if mode=='--dry-fault':ok=ok and s['completed']==['C','E'] and 'D' in s['holds'] and 'Z' not in s['sent']
   if mode=='--dry-fault-e':ok=ok and s['completed']==['C','D'] and 'E' in s['holds'] and 'Z' not in s['sent']
   results.append({'test':mode,'passed':s['passed'] if s else None,'planned':4,'sent_count':len(s['sent']) if s else None,'exit':r.returncode,'seconds':elapsed,'ok':ok,'actual_native':False})
   if not ok:raise RuntimeError('synthetic goal acceptance failed: '+mode+' (raw output deliberately omitted)')
 assert all(sha(ROOT/k)==v for k,v in manifest.items())
 print(json.dumps({'scope':'local synthetic reproduction only','python':sys.version.split()[0],'sqlite':sqlite3.sqlite_version,'source_verified':len(manifest),'results':results,'actual_native':False,'production':False,'published':False},indent=2))
if __name__=='__main__':main()
