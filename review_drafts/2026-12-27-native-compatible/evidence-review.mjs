import { assessRecord } from './record.mjs';

// Associate reported observations; this does not verify the underlying sources.
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
const nonblank = x => typeof x === 'string' && x.trim().length > 0;
const missing = x => x === undefined || x === null || (typeof x === 'string' && !nonblank(x));
const readPath = (x,path) => path === '$' ? x :
  path.replace(/\[(\d+)\]/g,'.$1').split('.').reduce((value,key)=>value?.[key],x);

export function assessEvidenceReview(record, report) {
  const original = assessRecord(record);
  const issues = [];
  const add = (severity,code,path,details={}) => issues.push({severity,code,path,...details});
  const pending = (code,path,details) => add('PENDING',code,path,details);
  const hold = (code,path,details) => add('HOLD',code,path,details);
  const textField = (value,path,label) => {
    if (missing(value)) {pending('MISSING_'+label,path);return false;}
    if (!nonblank(value)) {hold('INVALID_'+label,path);return false;}
    return true;
  };
  const result = () => ({
    state: issues.some(i=>i.severity==='HOLD') ? 'HOLD' :
      issues.length || original.state!=='READY_FOR_ACCEPTANCE' ? 'REVIEW_PENDING' : 'REVIEW_REPORTED',
    record_state: original.state, issues,
    authenticity:'NOT_EVALUATED', authorization:'NOT_EVALUATED', official_dd_record:'NOT_EVALUATED'
  });
  for (const issue of original.issues) {
    const value = readPath(record,issue.path);
    const code = 'RECORD_'+issue.code;
    const details = issue.observed === undefined ? {} : {observed:issue.observed};
    const unresolved = issue.code.startsWith('MISSING_') || issue.code==='STEP_NOT_DONE' ||
      (issue.code==='ACCEPTANCE_NOT_PASS' && issue.observed!=='FAIL') ||
      (issue.code.startsWith('INVALID_') && missing(value)) ||
      (issue.code==='INVALID_STEPS' && Array.isArray(value) && value.length===0);
    (unresolved?pending:hold)(code,issue.path,details);
  }

  const expected = new Set();
  const addExpected = ref => {if(nonblank(ref)) expected.add(ref);};
  if (Array.isArray(record?.required_steps)) {
    for (const s of record.required_steps) {addExpected(s?.evidence);addExpected(s?.result_ref);}
  }
  addExpected(record?.acceptance?.evidence);
  addExpected(record?.acceptance?.result_ref);
  addExpected(record?.final_result_ref);

  if (missing(report)) {pending('MISSING_REPORT','report');return result();}
  if (!object(report)) {hold('INVALID_REPORT','report');return result();}
  if (textField(report.case_id,'report.case_id','CASE_ID') && nonblank(record?.case_id) &&
    report.case_id!==record.case_id) hold('CASE_MISMATCH','report.case_id');
  // An explicit absence is a known fact, not an unspecified result.
  if (record?.final_result_ref === null && report.final_result_ref === null) {
    // Both report no final result; the original record remains pending.
  } else if (textField(report.final_result_ref,'report.final_result_ref','FINAL_RESULT_REF') &&
    (record?.final_result_ref === null ||
      (nonblank(record?.final_result_ref) && report.final_result_ref !== record.final_result_ref))) {
    hold('FINAL_RESULT_MISMATCH','report.final_result_ref');
  }

  const seen = new Set();
  if (missing(report.observations)) pending('MISSING_OBSERVATIONS','report.observations');
  else if (!Array.isArray(report.observations)) hold('INVALID_OBSERVATIONS','report.observations');
  else for(let i=0;i<report.observations.length;i++){
    const obs=report.observations[i], p='report.observations['+i+']';
    if (missing(obs)) {pending('MISSING_OBSERVATION',p);continue;}
    if (!object(obs)) {hold('INVALID_OBSERVATION',p);continue;}
    if (textField(obs.ref,p+'.ref','REF')) {
      if (seen.has(obs.ref)) hold('DUPLICATE_OBSERVATION',p+'.ref',{ref:obs.ref});
      seen.add(obs.ref);
      if (!expected.has(obs.ref)) hold('UNEXPECTED_REF',p+'.ref',{ref:obs.ref});
    }
    if (textField(obs.state,p+'.state','OBSERVATION_STATE')) {
      if (obs.state==='UNKNOWN') pending('OBSERVATION_UNKNOWN',p+'.state');
      else if (obs.state==='MISMATCH') hold('OBSERVATION_MISMATCH',p+'.state');
      else if (obs.state!=='REPORTED_MATCH') hold('INVALID_OBSERVATION_STATE',p+'.state');
    }
    textField(obs.reviewer,p+'.reviewer','REVIEWER');
    textField(obs.observed_at,p+'.observed_at','OBSERVED_AT');
  }
  for(const ref of expected) if(!seen.has(ref)) pending('MISSING_OBSERVATION','report.observations',{ref});
  return result();
}
