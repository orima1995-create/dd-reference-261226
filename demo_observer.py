"""Synthetic API example for local B + optional observer. No real native or network."""
from pathlib import Path
import sys,sqlite3,tempfile,secrets,time,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'B-release'/'engine'));sys.path.insert(0,str(root/'Pacing'))
from host_cli import LocalPort
from direct_core import Direct,Scope
from pacing_observer import Observer
import pacing_engine
def run():
 with tempfile.TemporaryDirectory(prefix='fixture-b-host-') as td:
  owner,worker=(secrets.token_hex(32) for _ in range(2));s=Scope('demo','seat-1',1,0);scope={'project':'demo','seat':'seat-1','generation':1,'epoch':0}
  p=LocalPort.create(Path(td)/'b-host.sqlite3',owner,worker,s);b=Direct(p)
  # Existing owner operation and worker operation; observer receives only
  # metadata AFTER normal B results, not worker payload or capabilities.
  b.send(owner,s,'demo-request','synthetic private content',int(time.time()),30)
  hint=b.next_hint(worker,s,int(time.time()))
  b.claim(worker,s,'demo-request',hint,int(time.time()),20)
  b.reply(worker,s,'demo-request','demo-reply',1,'synthetic result',int(time.time()))
  oc=sqlite3.connect(':memory:');pc=sqlite3.connect(':memory:')
  try:
   observer=Observer(oc,enabled=True);observer.register('demo-case',scope)
   owner_events=p.events(owner,s,'owner',0);seat_events=p.events(worker,s,'seat',0);snapshot=p.snapshot(owner)
   observer.observe('demo-case',scope,'owner',owner_events,snapshot,observed_at=time.time())
   observer.observe('demo-case',scope,'seat',seat_events,snapshot,observed_at=time.time())
   pacing_engine.initialize(pc);pacing_engine.append_case(pc,'demo-case','demo','research','deep','demo-reset')
   pacing_engine.append_capture(pc,'demo-case',0,100,'demo-reset','UNKNOWN')
   # Reply receipt is deliberately not injected as wake or owner acceptance.
   result=observer.combined_report('demo-case',pc,0,100)
   p.stop(owner,s);return result
  finally:oc.close();pc.close()
if __name__=='__main__':print(json.dumps(run(),indent=2,ensure_ascii=False))
