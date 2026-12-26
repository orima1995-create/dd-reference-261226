'''Produce static JSON from exact D engine inside synthetic memory only.'''
import json,sqlite3
from pathlib import Path
import pacing_engine as e,pacing_demo
p=Path(__file__).parent
data=pacing_demo.demo()
assert data==json.loads((p/'SYNTHETIC_UI_EXAMPLES.json').read_text(encoding='utf-8-sig'))
c=sqlite3.connect(':memory:');e.initialize(c)
e.append_case(c,'yellow','demo','research','deep','r',mode='direct');e.append_capture(c,'yellow',0,20,'r','COMPLETE')
for i in range(4):e.append_event(c,'r'+str(i),'yellow','rearm',i+1,'s1')
for i in range(2):e.append_event(c,'e'+str(i),'yellow','empty_rearm',i+5,'s1')
e.append_outcome(c,'yellow','pass',10)
e.append_anchor(c,'a','r',1,80,5,'percent','NONE_DECLARED');e.append_anchor(c,'b','r2',15,75,5,'percent','NONE_DECLARED')
data['yellow']=e.report(c,'yellow',0,20);data['anchors']['reset']=e.anchor_comparison(c,'a','b')
e.append_case(c,'conflict','partial','research','deep','r',mode='direct');e.append_capture(c,'conflict',0,20,'r','COMPLETE')
e.append_event(c,'dup','conflict','wake',1,'s1')
try:e.append_event(c,'dup','conflict','wake',2,'s1')
except ValueError:pass
else:raise AssertionError('conflict not rejected')
e.append_event(c,'alert','conflict','boundary_alert',3)
e.append_event(c,'limit','conflict','limit_hit',4)
e.append_result(c,'fail','conflict','fail',5,'f1')
data['conflict']=e.report(c,'conflict',0,20)
data['daily_partial']=e.daily_summary(c,0,20,project_id='partial')
assert data['conflict']['status']==data['daily_partial']['status']=='UNKNOWN'
assert all(data[n]['observed_retained']['fail_count']==1 and data[n]['observed_retained']['boundary_alert_events']==1 and data[n]['observed_retained']['limit_hit_events']==1 for n in ('conflict','daily_partial'))
c.close()
assert data['yellow']['status']=='YELLOW'
expected='const PRODUCER_REPORTS='+json.dumps(data,ensure_ascii=True,separators=(',',':'))+';\n'
if __name__=='__main__':
 import sys
 if sys.argv[1:]==['--generate']:(p/'producer_reports.js').write_text(expected,encoding='utf8')
 else:assert (p/'producer_reports.js').read_text(encoding='utf8')==expected
print('producer JSON exact, new yellow/reset actual producer, no UI calculation')
