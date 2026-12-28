// Display-only pure transformation. No IO, routes, credentials, receipts or dispatch.
const FIELDS=['request_id','case_id','sender','recipient','version','body','recorded_at','source_ref'];
const ID=/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/;
const BAD=/[\u0000-\u0008\u000B-\u001F\u007F-\u009F\u061C\u200E\u200F\u202A-\u202E\u2066-\u2069]/u;
function literal(s, field){
  if(typeof s!=='string'||s.length>8000||BAD.test(s)||!s.trim()) throw Error('invalid '+field);
  return s;
}
function id(s,field){if(typeof s!=='string'||!ID.test(s))throw Error('invalid '+field);return s;}
function timestamp(s){
  if(typeof s!=='string'||!/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{3})?Z$/.test(s))throw Error('invalid recorded_at');
  const d=new Date(s);
  if(!Number.isFinite(d.getTime())||d.toISOString()!==(s.includes('.')?s:s.replace('Z','.000Z')))throw Error('invalid recorded_at');
  return s;
}
function normalize(x){
  if(!x||Object.getPrototypeOf(x)!==Object.prototype)throw Error('object required');
  const ds=Object.getOwnPropertyDescriptors(x);
  if(Reflect.ownKeys(ds).length!==FIELDS.length||!FIELDS.every(k=>Object.hasOwn(ds,k)&&Object.hasOwn(ds[k],'value')&&ds[k].enumerable))throw Error('unexpected fields');
  const out={};
  for(const k of FIELDS)out[k]=k==='body'||k==='source_ref'?literal(ds[k].value,k):k==='recorded_at'?timestamp(ds[k].value):id(ds[k].value,k);
  return out;
}
function toDisplayEvent(input){
  const r=normalize(input);
  const kv=(key,value)=>({type:'kv',key,value});
  return {event_id:r.request_id,case_id:r.case_id,kind:'message',state:'planned',title:'Manual assigned message (display only)',blocks:[kv('request_id',r.request_id),kv('sender',r.sender),kv('recipient',r.recipient),kv('version',r.version),kv('recorded_at',r.recorded_at),kv('source_ref',r.source_ref),kv('verification','UNVERIFIED'),{type:'text',text:r.body}]};
}
function compareRecords(previous,next){
  const a=normalize(previous),b=normalize(next);
  if(a.request_id!==b.request_id)return 'DISTINCT';
  return JSON.stringify(a)===JSON.stringify(b)?'DUPLICATE':'ID_CONFLICT';
}
export {toDisplayEvent,compareRecords};
