// Pure JSON record consistency check. This returns no authorization.
const STEP_STATES = ['RUNNING','WAITING','HOLD','DONE','STOPPED','UNKNOWN'];
const ACCEPTANCE_STATES = ['PENDING','PASS','FAIL','UNKNOWN'];
const object = x => x !== null && typeof x === 'object' && !Array.isArray(x);
const nonblank = x => typeof x === 'string' && x.trim().length > 0;
const nullableString = x => x === null || typeof x === 'string';

export function assessRecord(record) {
  const issues = [];
  const add = (code, path, observed) => {
    const issue = {code, path};
    if (observed !== undefined) issue.observed = observed;
    issues.push(issue);
  };
  const result = () => ({
    state: issues.length === 0 ? 'READY_FOR_ACCEPTANCE' : 'HOLD',
    issues
  });
  const checkRef = (value, path, label, required) => {
    if (!nullableString(value)) add('INVALID_'+label, path);
    else if (required && !nonblank(value)) add('MISSING_'+label, path);
  };
  if (!object(record)) { add('INVALID_RECORD','$'); return result(); }
  if (record.version !== 1) add('INVALID_VERSION','version');
  if (!nonblank(record.case_id)) add('INVALID_CASE_ID','case_id');
  if (!nonblank(record.goal)) add('INVALID_GOAL','goal');
  if (!Array.isArray(record.required_steps) || record.required_steps.length === 0) {
    add('INVALID_STEPS','required_steps');
  } else {
    const ids = new Set();
    for (let i=0; i<record.required_steps.length; i++) {
      const s=record.required_steps[i], p='required_steps['+i+']';
      if (!object(s)) { add('INVALID_STEP',p); continue; }
      if (!nonblank(s.step_id)) add('INVALID_STEP_ID',p+'.step_id');
      else {
        const id=s.step_id.trim();
        if (ids.has(id)) add('DUPLICATE_STEP_ID',p+'.step_id',id);
        ids.add(id);
      }
      if (!STEP_STATES.includes(s.state)) add('INVALID_STEP_STATE',p+'.state');
      else if (s.state !== 'DONE') add('STEP_NOT_DONE',p+'.state',s.state);
      checkRef(s.evidence,p+'.evidence','STEP_EVIDENCE',s.state==='DONE');
      checkRef(s.result_ref,p+'.result_ref','STEP_RESULT_REF',s.state==='DONE');
    }
  }
  const a=record.acceptance;
  if (!object(a)) add('INVALID_ACCEPTANCE','acceptance');
  else {
    if (!ACCEPTANCE_STATES.includes(a.state)) add('INVALID_ACCEPTANCE_STATE','acceptance.state');
    else if (a.state !== 'PASS') add('ACCEPTANCE_NOT_PASS','acceptance.state',a.state);
    checkRef(a.evidence,'acceptance.evidence','ACCEPTANCE_EVIDENCE',a.state==='PASS');
    checkRef(a.result_ref,'acceptance.result_ref','ACCEPTANCE_RESULT_REF',a.state==='PASS');
  }
  checkRef(record.final_result_ref,'final_result_ref','FINAL_RESULT_REF',true);
  if (object(a) && nonblank(a.result_ref) && nonblank(record.final_result_ref) &&
      a.result_ref !== record.final_result_ref) {
    add('RESULT_REF_MISMATCH','acceptance.result_ref');
  }
  return result();
}
