"use strict";
// Read-only: suggestions from a supplied snapshot. ACT never dispatches a worker.
const valid = x => typeof x === "string" && x.trim().length > 0;
const record = x => !!x && typeof x === "object" && !Array.isArray(x);
function decide(s) {
  const ready=[], recheck=[], blocked=[], active=[];
  function result(decision,reason) {
    return {decision,reason,ready:ready.sort(),recheck:recheck.sort(),blocked:blocked.sort(),
            active:active.sort(),stop_allowed:["WAIT","COMPLETE","STOP"].includes(decision)};
  }
  const review = why => result("RECHECK",why);
  if(s?.user_stop===true) return result("STOP","user request");
  if(!record(s) || s.user_stop!==false || !record(s.global) || !valid(s.global.evidence))
    return review("check shared constraints");
  if(s.global.state==="BLOCKED" && valid(s.global.reason)) return result("STOP","shared constraint");
  if(s.global.state!=="CLEAR") return review("shared constraint unresolved");
  if(!valid(s.scope) || !valid(s.revision) || s.revision!==s.expected_revision ||
     s.inventory_complete!==true || !Array.isArray(s.tasks) || s.tasks.length>1000 ||
     !Number.isSafeInteger(s.free_slots) || s.free_slots<0) return review("check inventory, version and capacity");
  const graph=new Map(), order=[], marked=new Map();
  for(const t of s.tasks) {
    if(!record(t) || !valid(t.id) || t.id!==t.id.trim() || graph.has(t.id) ||
       !["DONE","READY","ASSIGNED","RUNNING","REVIEW","HOLD","UNKNOWN"].includes(t.state) ||
       !["ALLOWED","UNKNOWN","BLOCKED"].includes(t.permission) || !Array.isArray(t.deps) ||
       t.deps.length>s.tasks.length || !t.deps.every(valid) || new Set(t.deps).size!==t.deps.length)
      return review("invalid task or duplicate identifier");
    graph.set(t.id,t);
  }
  function visit(id) {
    if(marked.has(id)) return marked.get(id);
    const task=graph.get(id);
    if(!task) return false;
    marked.set(id,false);
    if(!task.deps.every(visit)) return false;
    order.push(task); marked.set(id,true); return true;
  }
  for(const id of graph.keys()) if(!visit(id)) return review("missing or circular dependency");
  const done=new Set();
  for(const t of order) {
    const ok=t.deps.every(id=>done.has(id));
    if(!valid(t.evidence)) recheck.push(t.id);
    else if(t.state==="DONE") {
      if(ok) done.add(t.id); else recheck.push(t.id);
    } else if(t.permission==="UNKNOWN" || ["UNKNOWN","ASSIGNED"].includes(t.state)) recheck.push(t.id);
    else if(["REVIEW","RUNNING"].includes(t.state)) {
      if(ok && t.permission==="ALLOWED" && t.observation_current===true && valid(t.owner) && valid(t.resume))
        active.push(t.id);
      else recheck.push(t.id);
    } else if(t.state==="HOLD" || t.permission==="BLOCKED") {
      if(t.condition_current===true && valid(t.blocker) && valid(t.resume)) blocked.push(t.id);
      else recheck.push(t.id);
    } else if(!ok) blocked.push(t.id);
    else if(t.conditions_met===true && (t.owner==null || t.owner==="")) ready.push(t.id);
    else recheck.push(t.id);
  }
  if(ready.length && s.free_slots>0) return result("ACT","independent work available");
  if(recheck.length || (ready.length && !active.length)) return review("confirm outstanding tasks or capacity");
  if(!valid(s.checkpoint_ref) || !valid(s.resume_ref)) return review("record the checkpoint and next step");
  if(done.size===graph.size) return result("COMPLETE","inventory accepted");
  return result("WAIT","documented wait or active work");
}
module.exports={decide};
if(require.main===module) {
  try {console.log(JSON.stringify(decide(JSON.parse(require("node:fs").readFileSync(0,"utf8")))));}
  catch {console.log(JSON.stringify(decide(null))); process.exitCode=2;}
}
