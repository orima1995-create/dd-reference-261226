import { assessRecord } from './record.mjs';

export function runTests(assess = assessRecord) {
  const fresh = () => ({
    version: 1, case_id: 'case-1', goal: 'example',
    required_steps: [
      {step_id:'s1', state:'DONE', evidence:'source-1', result_ref:'ref-1'},
      {step_id:'s2', state:'DONE', evidence:'source-2', result_ref:'ref-2'}
    ],
    acceptance:{state:'PASS', evidence:'audit-1', result_ref:'final-1'},
    final_result_ref:'final-1'
  });
  const tests = [];
  const check = (name, mutate, expected, issue) => tests.push({name, run:() => {
    const base = fresh();
    const input = mutate(base);
    const before = JSON.stringify(input);
    const out = assess(input);
    if (out.state !== expected) throw new Error('expected '+expected+'; got '+out.state);
    if (issue && !out.issues.some(x => x.code === issue)) throw new Error('missing issue '+issue);
    if (JSON.stringify(input) !== before) throw new Error('input mutated');
  }});
  const pass = 'READY_FOR_ACCEPTANCE', hold = 'HOLD';
  check('complete consistent record', x=>x, pass);
  check('null record', ()=>null, hold, 'INVALID_RECORD');
  check('missing version', x=>{delete x.version;return x}, hold, 'INVALID_VERSION');
  check('non-numeric version', x=>({...x,version:'1'}), hold, 'INVALID_VERSION');
  check('blank case id', x=>({...x,case_id:'  '}), hold, 'INVALID_CASE_ID');
  check('blank goal', x=>({...x,goal:''}), hold, 'INVALID_GOAL');
  check('missing steps', x=>{delete x.required_steps;return x}, hold, 'INVALID_STEPS');
  check('empty steps', x=>({...x,required_steps:[]}), hold, 'INVALID_STEPS');
  check('null step', x=>{x.required_steps[0]=null;return x}, hold, 'INVALID_STEP');
  check('invalid step id', x=>{x.required_steps[0].step_id=1;return x}, hold, 'INVALID_STEP_ID');
  check('duplicate step id', x=>{x.required_steps[1].step_id='s1';return x}, hold, 'DUPLICATE_STEP_ID');
  check('padded duplicate step id', x=>{x.required_steps[1].step_id=' s1 ';return x}, hold, 'DUPLICATE_STEP_ID');
  for(const state of ['RUNNING','WAITING','HOLD','STOPPED','UNKNOWN'])
    check('step '+state, x=>{x.required_steps[0].state=state;return x}, hold, 'STEP_NOT_DONE');
  check('invented state', x=>{x.required_steps[0].state='COMPLETE';return x}, hold, 'INVALID_STEP_STATE');
  check('no step evidence', x=>{x.required_steps[0].evidence=null;return x}, hold, 'MISSING_STEP_EVIDENCE');
  check('blank step result', x=>{x.required_steps[0].result_ref=' ';return x}, hold, 'MISSING_STEP_RESULT_REF');
  check('non-string step evidence', x=>{x.required_steps[0].evidence=12;return x}, hold, 'INVALID_STEP_EVIDENCE');
  check('missing nullable step result', x=>{delete x.required_steps[0].result_ref;return x}, hold, 'INVALID_STEP_RESULT_REF');
  check('missing acceptance', x=>{delete x.acceptance;return x}, hold, 'INVALID_ACCEPTANCE');
  for(const state of ['PENDING','FAIL','UNKNOWN'])
    check('acceptance '+state, x=>{x.acceptance.state=state;return x}, hold, 'ACCEPTANCE_NOT_PASS');
  check('invented acceptance state', x=>{x.acceptance.state='OK';return x}, hold, 'INVALID_ACCEPTANCE_STATE');
  check('null acceptance evidence', x=>{x.acceptance.evidence=null;return x}, hold, 'MISSING_ACCEPTANCE_EVIDENCE');
  check('null acceptance result', x=>{x.acceptance.result_ref=null;return x}, hold, 'MISSING_ACCEPTANCE_RESULT_REF');
  check('non-string acceptance evidence', x=>{x.acceptance.evidence={};return x}, hold, 'INVALID_ACCEPTANCE_EVIDENCE');
  check('missing acceptance result', x=>{delete x.acceptance.result_ref;return x}, hold, 'INVALID_ACCEPTANCE_RESULT_REF');
  check('null final ref', x=>({...x,final_result_ref:null}), hold, 'MISSING_FINAL_RESULT_REF');
  check('invalid final ref', x=>({...x,final_result_ref:8}), hold, 'INVALID_FINAL_RESULT_REF');
  check('final ref mismatch', x=>({...x,final_result_ref:'other'}), hold, 'RESULT_REF_MISMATCH');
  check('final ref padded mismatch', x=>({...x,final_result_ref:' final-1 '}), hold, 'RESULT_REF_MISMATCH');
  tests.push({name:'multiple blockers retained', run:()=>{
    const x=fresh();x.required_steps[0].state='UNKNOWN';x.acceptance.state='FAIL';x.final_result_ref=null;
    const codes=assess(x).issues.map(i=>i.code);
    for(const c of ['STEP_NOT_DONE','ACCEPTANCE_NOT_PASS','MISSING_FINAL_RESULT_REF']) if(!codes.includes(c)) throw new Error('missing '+c);
  }});
  return tests.map(({name,run})=>{try{run();return {name,pass:true}}catch(e){return {name,pass:false,error:e.message}}});
}
const results = runTests();
for(const r of results) console.log(r.pass?'PASS':'FAIL',r.name,r.error??'');
console.log(results.filter(r=>r.pass).length+'/'+results.length);
if(results.some(r=>!r.pass)) throw new Error('record contract tests failed');
