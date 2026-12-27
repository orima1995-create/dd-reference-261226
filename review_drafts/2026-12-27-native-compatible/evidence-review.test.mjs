import { assessEvidenceReview } from './evidence-review.mjs';
export function runEvidenceTests(assess=assessEvidenceReview) {
  const fresh=()=>{
    const record={version:1,case_id:'case-a',goal:'test',
      required_steps:[{step_id:'1',state:'DONE',evidence:'source-1',result_ref:'result-1'},{step_id:'2',state:'DONE',evidence:'source-1',result_ref:'result-2'}],
      acceptance:{state:'PASS',evidence:'audit',result_ref:'final'},final_result_ref:'final'};
    return {record,report:{case_id:'case-a',final_result_ref:'final',observations:['source-1','result-1','result-2','audit','final'].map(ref=>({ref,state:'REPORTED_MATCH',reviewer:'reviewer',observed_at:'2026-12-27T20:19:00+09:00'}))}};
  };
  const tests=[];
  const ok='REVIEW_REPORTED', pending='REVIEW_PENDING', hold='HOLD';
  const check=(name,mutate,expected,code)=>tests.push({name,run:()=>{
    const x=fresh();mutate(x);
    const before=JSON.stringify(x), out=assess(x.record,x.report);
    if(out.state!==expected) throw Error('expected '+expected+'; got '+out.state);
    if(code&&!out.issues.some(i=>i.code===code)) throw Error('missing '+code);
    if(out.authenticity!=='NOT_EVALUATED'||out.authorization!=='NOT_EVALUATED'||out.official_dd_record!=='NOT_EVALUATED')throw Error('unauthorized evaluation');
    if(JSON.stringify(x)!==before) throw Error('mutated input');
  }});
  check('complete report; repeated input ref aggregated',x=>{},ok);
  check('missing report',x=>delete x.report,pending,'MISSING_REPORT');
  check('null report',x=>x.report=null,pending,'MISSING_REPORT');
  check('nonobject report',x=>x.report=[],hold,'INVALID_REPORT');
  check('missing case',x=>delete x.report.case_id,pending,'MISSING_CASE_ID');
  check('blank case',x=>x.report.case_id=' ',pending,'MISSING_CASE_ID');
  check('different case',x=>x.report.case_id='case-b',hold,'CASE_MISMATCH');
  check('missing final',x=>delete x.report.final_result_ref,pending,'MISSING_FINAL_RESULT_REF');
  check('explicit null record final contradicts report claiming a final',x=>{x.record.final_result_ref=null;x.report.final_result_ref='unrelated-claimed-final'},hold,'FINAL_RESULT_MISMATCH');
  check('explicit null final on both sides stays pending',x=>{x.record.final_result_ref=null;x.report.final_result_ref=null},pending,'RECORD_MISSING_FINAL_RESULT_REF');
  check('explicit null record final and absent report final distinguished',x=>{x.record.final_result_ref=null;delete x.report.final_result_ref},pending,'MISSING_FINAL_RESULT_REF');
  check('different final',x=>x.report.final_result_ref='other',hold,'FINAL_RESULT_MISMATCH');
  check('missing observations',x=>delete x.report.observations,pending,'MISSING_OBSERVATIONS');
  check('empty observations',x=>x.report.observations=[],pending,'MISSING_OBSERVATION');
  check('observations wrong type',x=>x.report.observations={},hold,'INVALID_OBSERVATIONS');
  check('missing one ref',x=>x.report.observations.pop(),pending,'MISSING_OBSERVATION');
  check('duplicate report ref',x=>x.report.observations.push({...x.report.observations[0]}),hold,'DUPLICATE_OBSERVATION');
  check('unrelated ref',x=>x.report.observations.push({...x.report.observations[0],ref:'unrelated'}),hold,'UNEXPECTED_REF');
  check('blank observation ref',x=>x.report.observations[0].ref=' ',pending,'MISSING_REF');
  check('invalid observation',x=>x.report.observations[0]=42,hold,'INVALID_OBSERVATION');
  check('UNKNOWN report',x=>x.report.observations[0].state='UNKNOWN',pending,'OBSERVATION_UNKNOWN');
  check('MISMATCH report',x=>x.report.observations[0].state='MISMATCH',hold,'OBSERVATION_MISMATCH');
  check('missing observation state',x=>delete x.report.observations[0].state,pending,'MISSING_OBSERVATION_STATE');
  check('invalid observation state',x=>x.report.observations[0].state='PASS',hold,'INVALID_OBSERVATION_STATE');
  check('blank reviewer',x=>x.report.observations[0].reviewer='',pending,'MISSING_REVIEWER');
  check('missing observation timestamp',x=>delete x.report.observations[0].observed_at,pending,'MISSING_OBSERVED_AT');
  check('nonstring reviewer',x=>x.report.observations[0].reviewer=7,hold,'INVALID_REVIEWER');
  check('record WAITING',x=>x.record.required_steps[0].state='WAITING',pending,'RECORD_STEP_NOT_DONE');
  check('record UNKNOWN',x=>x.record.required_steps[0].state='UNKNOWN',pending,'RECORD_STEP_NOT_DONE');
  check('record HOLD',x=>x.record.required_steps[0].state='HOLD',pending,'RECORD_STEP_NOT_DONE');
  check('record DONE evidence missing',x=>{x.record.required_steps[0].evidence=null; x.record.required_steps[1].evidence=null;x.report.observations.shift()},pending,'RECORD_MISSING_STEP_EVIDENCE');
  check('record acceptance PENDING',x=>x.record.acceptance.state='PENDING',pending,'RECORD_ACCEPTANCE_NOT_PASS');
  check('record acceptance FAIL',x=>x.record.acceptance.state='FAIL',hold,'RECORD_ACCEPTANCE_NOT_PASS');
  check('record acceptance result mismatch',x=>x.record.acceptance.result_ref='other',hold,'RECORD_RESULT_REF_MISMATCH');
  check('record duplicate step',x=>x.record.required_steps[1].step_id='1',hold,'RECORD_DUPLICATE_STEP_ID');
  check('record invalid',x=>x.record=3,hold,'RECORD_INVALID_RECORD');
  check('mismatch wins over missing',x=>{x.report.observations[0].state='MISMATCH';delete x.report.case_id;},hold,'OBSERVATION_MISMATCH');
  check('reported matches are not proof, even invented refs',x=>{x.record.required_steps[0].result_ref='invented';x.report.observations[1].ref='invented'},ok);
  return tests.map(({name,run})=>{try{run();return {name,pass:true}}catch(e){return {name,pass:false,error:e.message}}});
}
const results=runEvidenceTests();
for(const r of results) console.log(r.pass?'PASS':'FAIL',r.name,r.error??'');
console.log(results.filter(r=>r.pass).length+'/'+results.length);
if(results.some(r=>!r.pass)) throw Error('evidence review tests failed');
