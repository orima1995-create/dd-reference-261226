"use strict";
const assert=require("node:assert/strict"),{decide}=require("./decide.cjs");
const sample=require("./example.json");
const [north,south,shipping]=sample.tasks;
const row=(id,mods={})=>({...north,id,...mods});
const a=row("a"), wait={...shipping,id:"w"}, depends=row("b",{deps:["w"]});
const running=row("r",{state:"RUNNING",owner:"analyst",resume:"result saved",observation_current:true});
const accepted=row("d",{state:"DONE"});
const state=(tasks,patch={})=>({...sample,tasks,...patch});
const tests=[
 [sample,"ACT",["北社の照合","南社の照合"]],
 [state([wait,depends,a]),"ACT",["a"]],
 [state([a,{...wait,state:"UNKNOWN"}]),"ACT",["a"]],
 [state([row("r",{state:"ASSIGNED"})]),"RECHECK"],
 [state([running]),"WAIT"],
 [state([{...running,owner:null}]),"RECHECK"],
 [state([wait,depends]),"WAIT"],
 [state([{...wait,resume:""}]),"RECHECK"],
 [state([{...wait,condition_current:false}]),"RECHECK"],
 [state([a,{...wait,permission:"BLOCKED"}]),"ACT",["a"]],
 [state([row("r",{permission:"UNKNOWN"})]),"RECHECK"],
 [{user_stop:true},"STOP"],
 [state([a],{global:{state:"BLOCKED",evidence:"sample",reason:"budget"}}),"STOP"],
 [state([a],{global:{state:"UNKNOWN",evidence:"sample"}}),"RECHECK"],
 [state([accepted]),"COMPLETE"],
 [state([{...accepted,evidence:""}]),"RECHECK"],
 [state([depends]),"RECHECK"],
 [state([depends,row("w",{deps:["b"]})]),"RECHECK"],
 [state([a,a]),"RECHECK"],
 [state([a],{revision:"stale"}),"RECHECK"],
 [state([a],{inventory_complete:false}),"RECHECK"],
 [state([a,running],{free_slots:0}),"WAIT",["a"]],
 [state([a],{free_slots:0}),"RECHECK",["a"]],
 [state([wait],{checkpoint_ref:null}),"RECHECK"],
 [state([{...a,conditions_met:false}]),"RECHECK"],
 [state([{...a,owner:"planner"}]),"RECHECK"],
 [state([]),"COMPLETE"],
 [state([a],{user_stop:null}),"RECHECK"],
 [state([row("a",{deps:["d"]}),accepted]),"ACT",["a"]],
 [state([row("a",{deps:["d"]}),{...accepted,evidence:null}]),"RECHECK"],
 [null,"RECHECK"],
 [state([a,row("r",{state:"ASSIGNED"})]),"ACT",["a"]],
 [state([],{global:{state:"BLOCKED",reason:"budget"}}),"RECHECK"],
 [state([a],{global:{state:"CLEAR"}}),"RECHECK"],
 [state([{...running,resume:""}]),"RECHECK"],
 [state([{...running,observation_current:false}]),"RECHECK"]
];
for(const stateName of ["HOLD","UNKNOWN","ASSIGNED"]) {
  const rows=[{...wait,state:stateName},a,depends];
  for(const tasks of [rows,[...rows].reverse()]) tests.push([state(tasks),"ACT",["a"]]);
}
assert.equal(tests.length,42);
tests.forEach(([input,expected,ids=[]],i)=>{
  const output=decide(input);
  assert.equal(output.decision,expected,"case "+(i+1));
  assert.deepEqual(output.ready,ids,"case "+(i+1));
  assert.equal(output.stop_allowed,["WAIT","COMPLETE","STOP"].includes(expected));
});
console.log("PASS: 42/42 synthetic decisions, no dispatch");
