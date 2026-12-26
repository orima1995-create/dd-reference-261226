"""Synthetic only; no files, credentials, production or network."""
import sqlite3,json
import pacing_engine as e
def demo():
 c=sqlite3.connect(':memory:');e.initialize(c)
 def add(cid,start,complete=True,wakes=0,outcome=None):
  e.append_case(c,cid,'demo','research','deep','r',mode='direct');e.append_capture(c,cid,start,start+10,'r','COMPLETE' if complete else 'UNKNOWN')
  for n in range(wakes):e.append_event(c,cid+'w'+str(n),cid,'wake',start+1+n,'s1')
  if outcome:e.append_outcome(c,cid,outcome,start+9)
 for i in range(3):add('base'+str(i),i*10,wakes=1,outcome='pass')
 add('green',30,wakes=1,outcome='pass');add('red',40,wakes=4,outcome='pass');add('zero',50);add('unknown',60,complete=False)
 e.append_event(c,'limit','red','limit_hit',48,None,None)
 e.append_anchor(c,'before','r',0,80,5,'percent','NONE_DECLARED',window_kind='h5',reset_at=100)
 e.append_anchor(c,'after','r',50,70,5,'percent','NONE_DECLARED',window_kind='h5',reset_at=100)
 e.append_anchor(c,'mixed','r',60,65,5,'percent','UNKNOWN',window_kind='h5',reset_at=100)
 data={'green':e.pacing_vs_7day(c,'green',30,40),'red':e.pacing_vs_7day(c,'red',40,50),'zero':e.report(c,'zero',50,60),'unknown':e.report(c,'unknown',60,70),'anchors':{'display_only':e.anchor_comparison(c,'before','after'),'unknown_mix':e.anchor_comparison(c,'after','mixed')},'daily':e.daily_summary(c,0,60,project_id='demo'),'old_performance_comparison':None}
 c.close();return data
if __name__=='__main__':print(json.dumps(demo(),indent=2,ensure_ascii=False))
