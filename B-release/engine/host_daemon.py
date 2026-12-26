"""Local stdio facade: explicit owner startup reconciliation then delegate exact host commands. No network."""
import json,sys
from host_cli import run,LocalPort,Refused

def main(path):
 opened=False
 for line in sys.stdin:
  try:
   d=json.loads(line);op=d['op']
   if not opened:
    if op!='open':raise Refused('owner open first')
    out=run(path,{'op':'reconcile_restart','cap':d['cap']});opened=True
   elif op=='close':
    p=LocalPort(path);out=p.close_host(d['cap'])
    print(json.dumps({'ok':True,'result':out}),flush=True);return
   elif op in ('open','init','reconcile_restart'):raise Refused('explicit lifecycle operation not allowed here')
   else:out=run(path,d)
   print(json.dumps({'ok':True,'result':out}),flush=True)
  except Exception:print(json.dumps({'ok':False,'status':'REFUSED_OR_HOLD'}),flush=True)
if __name__=='__main__':main(sys.argv[1])
