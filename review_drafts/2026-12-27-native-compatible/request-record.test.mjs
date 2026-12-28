export function runTests(api, bridge) {
  const equal=(a,b)=>{if(JSON.stringify(a)!==JSON.stringify(b))throw Error('mismatch');};
  const mustThrow=(fn)=>{let caught=false;try{fn()}catch(e){if(!(e instanceof Error)||! /^(invalid |unexpected fields|object required)/.test(e.message))throw e;caught=true}if(!caught)throw Error('expected rejection');};
  const template={request_id:'synthetic-001',case_id:'synthetic-case',sender:'fixture-author',recipient:'fixture-reader',version:'1',body:'\t 確認用本文\n\nnot executable <script> & 😀  ',recorded_at:'2026-12-28T00:00:00Z',source_ref:'fixture:manual-record-001'};
  const results=[];
  function test(name,fn){try{fn();results.push([name,'PASS'])}catch(e){results.push([name,'FAIL',String(e.message)])}}
  test('normal six-field planned message',()=>{const out=api.toDisplayEvent(template);equal(Object.keys(out),['event_id','case_id','kind','state','title','blocks']);equal([out.event_id,out.case_id,out.kind,out.state],['synthetic-001','synthetic-case','message','planned']);const decoded=bridge.read(bridge.render(out).markdown);equal(decoded.type,'candidate');equal(decoded.card.executable,false);equal(decoded.card.authoritative,false);equal(decoded.card.delivery,'planned');});
  test('missing recipient rejected',()=>{const {recipient,...x}=template;mustThrow(()=>api.toDisplayEvent(x));});
  test('invalid type rejected',()=>{mustThrow(()=>api.toDisplayEvent({...template,body:42}));mustThrow(()=>api.toDisplayEvent({...template,recipient:['fixture-reader']}));});
  test('duplicate vs conflicting content distinguished',()=>{equal(api.compareRecords(template,{...template}),'DUPLICATE');equal(api.compareRecords(template,{...template,body:'different'}),'ID_CONFLICT');equal(api.compareRecords(template,{...template,version:'2'}),'ID_CONFLICT');equal(api.compareRecords(template,{...template,recipient:'other'}),'ID_CONFLICT');equal(api.compareRecords(template,{...template,request_id:'synthetic-002'}),'DISTINCT');});
  test('body preserved through actual bridge roundtrip',()=>{const d=bridge.read(bridge.render(api.toDisplayEvent(template)).markdown);equal(d.envelope.blocks.find(x=>x.type==='text').text,template.body);equal(d.envelope.blocks.find(x=>x.key==='recipient').value,template.recipient);equal(d.envelope.blocks.find(x=>x.key==='verification').value,'UNVERIFIED');});
  test('status/authority smuggling rejected',()=>{mustThrow(()=>api.toDisplayEvent({...template,state:'received'}));mustThrow(()=>api.toDisplayEvent({...template,authorization:true}));});
  test('invalid timestamp and empty source rejected',()=>{mustThrow(()=>api.toDisplayEvent({...template,recorded_at:'2026-02-30T00:00:00Z'}));mustThrow(()=>api.toDisplayEvent({...template,source_ref:' '}));});
  test('bridge incompatible controls rejected without normalization',()=>{mustThrow(()=>api.toDisplayEvent({...template,body:'A\u0000B'}));});
  test('input unchanged and accessor rejected',()=>{const x=Object.freeze({...template});const before=JSON.stringify(x);api.toDisplayEvent(x);equal(JSON.stringify(x),before);const y={...template};Object.defineProperty(y,'body',{get(){throw Error('getter invoked')},enumerable:true});mustThrow(()=>api.toDisplayEvent(y));});
  test('same fields with reordered keys duplicate',()=>{const x=Object.fromEntries(Object.entries(template).reverse());equal(api.compareRecords(template,x),'DUPLICATE');});
  test('long body rejected, not truncated',()=>{mustThrow(()=>api.toDisplayEvent({...template,body:'x'.repeat(8001)}));});
  return results;
}

import { createBridge } from './bridge.mjs';
import * as api from './request-record.mjs';
const results=runTests(api,createBridge());
for(const row of results) console.log(row[1],row[0],row[2]??'');
console.log(results.filter(row=>row[1]==='PASS').length+'/'+results.length);
if(results.some(row=>row[1]!=='PASS')) process.exitCode=1;
