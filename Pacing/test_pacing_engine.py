import unittest,sqlite3
import pacing_engine as e
class Pacing(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);self.c.row_factory=sqlite3.Row
  e.initialize(self.c)
 def case(self,id='a',start=0,end=100,reset='r',complete=True):
  e.append_case(self.c,id,'p','research','deep',reset)
  e.append_capture(self.c,id,start,end,reset,'COMPLETE' if complete else 'UNKNOWN')
 def event(self,id,kind,time,case='a',actor=None,ref=None):
  return e.append_event(self.c,id,case,kind,time,actor,ref)
 def test_append_exact_dedup_collision_no_modify(self):
  self.case();self.event('x','wake',1,actor='s1');self.assertFalse(self.event('x','wake',1,actor='s1'))
  with self.assertRaises(ValueError):self.event('x','wake',2,actor='s1')
  self.assertEqual(e.report(self.c,'a',0,100)['status'],'UNKNOWN')
  with self.assertRaises(sqlite3.DatabaseError):self.c.execute("UPDATE pacing_events SET event_time=3")
  with self.assertRaises(sqlite3.DatabaseError):self.c.execute("DELETE FROM pacing_events")
 def test_complete_metrics_accepted_and_independent_distinct(self):
  self.case()
  for x in [('w','wake',1,'s1',None),('s','work_start',2,'s1',None),('ss','work_start',3,'s2',None),('q','request',4,'s1','req'),('r','reply',5,'s1','req'),('rr','rework',6,'s1','res'),('ee','empty_rearm',7,'s1',None),('es','work_end',8,'s1',None),('et','work_end',9,'s2',None),('ac','owner_accept',10,None,'res'),('ip','independent_pass',11,'s2','res')]:self.event(x[0],x[1],x[2],actor=x[3],ref=x[4])
  p=e.report(self.c,'a',0,100)
  self.assertEqual((p['metrics']['accepted'],p['metrics']['independent_pass'],p['metrics']['roundtrips'],p['metrics']['max_concurrent'],p['metrics']['rearm_empty'],p['metrics']['rework']),(1,1,1,2,1,1))
  e.append_outcome(self.c,'a','pass',99);p=e.report(self.c,'a',0,100)
  self.assertEqual(p['metrics']['activity_per_pass'],3)
  self.assertIsNone(p['official_remaining']);self.assertIsNone(p['inference_tokens']);self.assertFalse(p['auto_stop'])
 def test_zero_complete_not_missing(self):
  self.case();self.case('b',complete=False)
  a=e.report(self.c,'a',0,100);b=e.report(self.c,'b',0,100)
  self.assertEqual(a['metrics']['activity'],0);self.assertIsNone(a['metrics']['activity_per_pass']);self.assertIsNone(b['metrics']['activity'])
 def test_invalid_reset_and_late_conflict(self):
  self.case();self.assertRaises(ValueError,e.append_capture,self.c,'a',100,200,'new','COMPLETE')
  self.event('same','wake',5,actor='s1');self.assertRaises(ValueError,self.event,'same','wake',105,'a','s1')
  self.assertEqual(e.report(self.c,'a',0,99)['status'],'UNKNOWN')
 def test_missing_pair_and_concurrency_unknown_not_zero(self):
  self.case();self.event('s','work_start',2,actor='s1');self.event('r','reply',5,actor='s1',ref='missing')
  p=e.report(self.c,'a',0,100)
  self.assertIsNone(p['metrics']['roundtrips']);self.assertIsNone(p['metrics']['max_concurrent'])
 def test_manual_display_resolution_missing_external_and_reset(self):
  self.case()
  for id,t,v,x,r in [('x',0,80,'NONE_DECLARED','r'),('y',100,70,'NONE_DECLARED','r'),('z',200,65,'UNKNOWN','r'),('z2',300,90,'NONE_DECLARED','new')]:
   e.append_anchor(self.c,id,r,t,v,5,'percent',x)
  self.assertEqual(e.anchor_comparison(self.c,'x','y')['display_delta_bounds'],[0,20])
  self.assertIsNone(e.anchor_comparison(self.c,'y','z')['display_delta_bounds'])
  self.assertIsNone(e.anchor_comparison(self.c,'y','z2')['display_delta_bounds'])
  self.assertIsNone(e.anchor_comparison(self.c,'x','y')['official_usage'])
 def fill(self,id,start,wakes,accepted=20):
  self.case(id,start,start+100)
  for n in range(accepted):
   self.event(id+'a'+str(n),'owner_accept',start+n+1,case=id,ref='result'+str(n));e.append_result(self.c,id+'pass'+str(n),id,'pass',start+n+1,'result'+str(n))
  for n in range(wakes):self.event(id+'w'+str(n),'wake',start+n+1,case=id,actor='s1')
 def test_compare_thresholds_preserve_independent_review(self):
  self.fill('b',0,20);self.fill('c',100,40);self.fill('d',200,25)
  base=e.report(self.c,'b',0,100);red=e.compare(e.report(self.c,'c',100,200),base);green=e.compare(e.report(self.c,'d',200,300),base)
  self.assertEqual(red['status'],'RED');self.assertEqual(green['status'],'YELLOW');self.assertFalse(red['auto_stop']);self.assertFalse(red['auto_complete']);self.assertTrue(red['preserve_independent_review'])
 def test_no_cross_reset_overlap_small_sample_and_no_fake_tokens(self):
  self.fill('b',0,20);self.fill('c',100,20,19)
  b=e.report(self.c,'b',0,100);c=e.report(self.c,'c',100,200)
  self.assertEqual(e.compare(c,b)['status'],'UNKNOWN');self.assertEqual(e.compare(b,b)['status'],'UNKNOWN')
 def test_metadata_only_types_no_payload(self):
  self.case()
  for kind,actor,ref in [('body','s1',None),('wake','secret with spaces',None),('request','s1',None),('owner_accept','s1','res')]:
   with self.assertRaises(ValueError):self.event('bad',kind,1,actor=actor,ref=ref)
  self.assertRaises(ValueError,e.append_case,self.c,'x','p','free-text','deep','r')
if __name__=='__main__':unittest.main()

class Additional(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);e.initialize(self.c)
 def case(self,id='a',start=0,end=100,reset='r'):
  e.append_case(self.c,id,'p','research','deep',reset,mode='direct');e.append_capture(self.c,id,start,end,reset,'COMPLETE')
 def test_daily_counts_fail_hold_and_baseline_scope(self):
  self.case('a',0,100);self.case('b',100,200)
  e.append_result(self.c,'ra','a','fail',50,'x');e.append_result(self.c,'rb','b','hold',150,'x')
  e.append_event(self.c,'wa','a','wake',1,'s1');e.append_event(self.c,'wb','b','wake',101,'s2')
  q=e.daily_summary(self.c,0,200,project_id='p')
  self.assertEqual((q['metrics']['pass_count'],q['metrics']['fail_count'],q['metrics']['hold_count'],q['metrics']['activity']),(0,1,1,2));self.assertIsNone(q['metrics']['activity_per_pass'])
 def test_chars_parent_ratio_is_not_tokens_and_limit_no_auto(self):
  self.case()
  e.append_event(self.c,'a1','a','parent_read',1,None,'r',chars=70)
  e.append_event(self.c,'a2','a','result_saved',2,'s1','r',chars=30,ok=True)
  e.append_event(self.c,'a3','a','limit_hit',3,None,None)
  e.append_result(self.c,'a4','a','pass',4,'r')
  p=e.report(self.c,'a',0,100)
  self.assertEqual(p['metrics']['parent_load_ratio'],0.7);self.assertEqual(p['status'],'RED');self.assertFalse(p['auto_stop']);self.assertIsNone(p['inference_tokens'])
 def test_no_second_result_same_case_result_id_and_window_unknown(self):
  self.case();e.append_result(self.c,'r1','a','pass',10,'x')
  with self.assertRaises(ValueError):e.append_result(self.c,'r2','a','fail',11,'x')
  self.assertRaises(ValueError,e.append_capture,self.c,'a',50,120,'r','COMPLETE')
 def test_stop_is_event_not_mutation(self):
  self.case();e.append_event(self.c,'st','a','stop',10,None,None)
  e.append_event(self.c,'w','a','wake',11,'s1')
  p=e.report(self.c,'a',0,100)
  self.assertEqual(p['status'],'RED');self.assertFalse(p['auto_stop'])

class Baseline(unittest.TestCase):
 def setUp(self):self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);e.initialize(self.c)
 def add(self,id,start,mode='direct',reset='r'):
  e.append_case(self.c,id,'p','research','deep',reset,mode=mode);e.append_capture(self.c,id,start,start+10,reset,'COMPLETE')
  e.append_event(self.c,'w'+id,id,'wake',start+1,'s1');e.append_outcome(self.c,id,'pass',start+2)
 def test_past_7day_matched_baseline_minimum_three_and_mode(self):
  for i in range(3):self.add('b'+str(i),i*10)
  self.add('other',30,mode='all6')
  self.add('cur',40)
  a=e.matched_baseline(self.c,'cur',40,50);self.assertEqual(a['provenance']['case_count'],3);self.assertEqual(a['metrics']['activity_per_pass'],1)
  self.assertEqual(e.pacing_vs_7day(self.c,'cur',40,50)['status'],'GREEN')
  self.add('newreset',60,reset='new');self.assertEqual(e.pacing_vs_7day(self.c,'newreset',60,70)['status'],'UNKNOWN')
 def test_uncovered_case_results_daily_unknown(self):
  self.add('seen',0);e.append_case(self.c,'missing','p','research','deep','r',mode='direct');e.append_event(self.c,'miss','missing','wake',15,'s1')
  r=e.daily_summary(self.c,0,20,project_id='p');self.assertEqual(r['provenance']['capture'],'UNKNOWN');self.assertIsNone(r['metrics']['activity'])

class AnchorBoundary(unittest.TestCase):
 def setUp(self):self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);e.initialize(self.c)
 def test_horizon_resolution_equal_and_external(self):
  e.append_anchor(self.c,'a','r',0,80,5,'percent','NONE_DECLARED',window_kind='h5',reset_at=100)
  e.append_anchor(self.c,'b','r',10,75,5,'percent','NONE_DECLARED',window_kind='h5',reset_at=100)
  e.append_anchor(self.c,'c','r',20,60,5,'percent','NONE_DECLARED',window_kind='week',reset_at=100)
  self.assertEqual(e.anchor_comparison(self.c,'a','b')['status'],'UNKNOWN');self.assertEqual(e.anchor_comparison(self.c,'a','c')['status'],'UNKNOWN')
  self.assertRaises(ValueError,e.append_anchor,self.c,'d','r',101,50,5,'percent','NONE_DECLARED',window_kind='h5',reset_at=100)
 def test_store_refuses_A_tables(self):
  c=sqlite3.connect(':memory:');self.addCleanup(c.close);c.execute('CREATE TABLE requests(id TEXT)')
  self.assertRaises(ValueError,e.initialize,c)

class UnknownRetention(unittest.TestCase):
 def test_observed_failure_and_alert_not_dropped_when_capture_missing(self):
  c=sqlite3.connect(':memory:');self.addCleanup(c.close);e.initialize(c)
  e.append_case(c,'a','p','audit','deep','r');e.append_result(c,'r1','a','fail',1,'x')
  e.append_event(c,'e1','a','boundary_alert',2,None,None)
  r=e.report(c,'a',0,100)
  self.assertEqual(r['status'],'UNKNOWN');self.assertIsNone(r['metrics']['fail_count'])
  self.assertEqual(r['observed_retained']['fail_count'],1);self.assertEqual(r['observed_retained']['boundary_alert_events'],1);self.assertTrue(r['actions'])

class IndependentBoundaries(unittest.TestCase):
 def setUp(self):
  self.c=sqlite3.connect(':memory:');self.addCleanup(self.c.close);e.initialize(self.c)
  for cid in ('a','b'):
   e.append_case(self.c,cid,'p','research','deep','r');e.append_capture(self.c,cid,0,100,'r','COMPLETE')
 def test_capture_conflict_marks_unknown_keeps_original(self):
  e.append_event(self.c,'w','a','wake',5,'s1')
  self.assertFalse(e.append_capture(self.c,'a',0,100,'r','COMPLETE'))
  with self.assertRaises(ValueError):e.append_capture(self.c,'a',0,100,'r','UNKNOWN')
  self.assertEqual(e.report(self.c,'a',0,100)['status'],'UNKNOWN')
  self.assertIsNone(e.report(self.c,'a',0,100)['metrics']['activity'])
  self.assertEqual(self.c.execute("SELECT status FROM pacing_captures WHERE case_id='a'").fetchone()[0],'COMPLETE')
  self.assertEqual(e.report(self.c,'b',0,100)['metrics']['activity'],0)
 def test_cross_table_id_conflicts_both_directions_and_cases(self):
  e.append_event(self.c,'same','a','wake',5,'s1')
  with self.assertRaises(ValueError):e.append_result(self.c,'same','b','fail',6,'res')
  self.assertIsNone(e.report(self.c,'a',0,100)['metrics']['activity']);self.assertIsNone(e.report(self.c,'b',0,100)['metrics']['fail_count'])
  self.assertEqual(self.c.execute('SELECT count(*) FROM pacing_events').fetchone()[0],1)
  self.assertEqual(self.c.execute('SELECT count(*) FROM pacing_results').fetchone()[0],0)
  e.append_result(self.c,'rev','a','pass',7,'res2')
  with self.assertRaises(ValueError):e.append_event(self.c,'rev','b','retry',8,'s2')
  self.assertEqual(self.c.execute('SELECT count(*) FROM pacing_conflicts').fetchone()[0],4)
 def test_daily_unknown_preserves_recorded_urgent_alert(self):
  e.append_event(self.c,'limit','a','limit_hit',5,None,None)
  e.append_event(self.c,'alert','b','boundary_alert',6,None,None)
  r=e.daily_summary(self.c,0,100,project_id='p')
  self.assertEqual(r['status'],'UNKNOWN');self.assertTrue(r['actions'])
  self.assertEqual(r['observed_retained']['limit_hit_events'],1);self.assertEqual(r['observed_retained']['boundary_alert_events'],1)
  self.assertFalse(r['auto_stop'])
  with self.assertRaises(ValueError):e.append_capture(self.c,'a',0,100,'r','UNKNOWN')
  r=e.daily_summary(self.c,0,100,project_id='p')
  self.assertIsNone(r['metrics']['activity']);self.assertTrue(r['actions']);self.assertEqual(r['observed_retained']['limit_hit_events'],1)
