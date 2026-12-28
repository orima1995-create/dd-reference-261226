import { handleHarnessJSON } from './harness.mjs';

export function runHarnessTests(handle) {
  const envelope={event_id:'demo-event-1',case_id:'demo-case-1',kind:'message',state:'normal',title:'Synthetic example / 合成例',blocks:[{type:'text',text:'Example result'},{type:'image',artifact_id:'demo-image'},{type:'code',code:'<script>literal</script>'}]};
  const render=(e=envelope,extra={})=>handle(JSON.stringify({schema:'new-sd-harness/1',op:'render',envelope:e,...extra}));
  const read=markdown=>handle(JSON.stringify({schema:'new-sd-harness/1',op:'read',markdown}));
  const safe=x=>x.view_only===true&&x.authoritative===false&&x.executable===false;
  const tests=[
    ['render canonical',()=>render().ok&&render().data.type==='rendered'],
    ['round trip exact',()=>JSON.stringify(read(render().data.markdown).data.envelope)===JSON.stringify(envelope)],
    ['candidate non-authoritative',()=>{const r=read(render().data.markdown);return safe(r)&&r.data.card.authoritative===false&&r.data.card.executable===false;}],
    ['render non-authoritative',()=>safe(render())&&render().data.card.authoritative===false&&render().data.card.executable===false],
    ['no receipt from input',()=>!render({...envelope,state:'received'},{receipt:{event_id:envelope.event_id}}).ok],
    ['posted unconfirmed',()=>render({...envelope,state:'posted'}).data.card.delivery==='unknown'],
    ['received unconfirmed',()=>render({...envelope,state:'received'}).data.card.delivery==='unknown'],
    ['approval non-executable',()=>{const r=render({...envelope,kind:'approval',state:'approval_wait'});return safe(r)&&r.data.card.executable===false;}],
    ['plain text not echoed',()=>{const r=read('secret-demo-text');return r.data.type==='external_text'&&!JSON.stringify(r).includes('secret-demo-text');}],
    ['tampered frame external',()=>read(render().data.markdown+'\nchanged').data.type==='external_text'],
    ['invalid JSON',()=>handle('{').error==='INVALID_JSON'],
    ['version mismatch',()=>handle('{"schema":"new-sd-harness/2","op":"read","markdown":""}').error==='UNSUPPORTED_SCHEMA'],
    ['null input',()=>!handle('null').ok],
    ['unknown operation',()=>handle('{"schema":"new-sd-harness/1","op":"send"}').error==='UNSUPPORTED_REQUEST'],
    ['extra authority rejected',()=>!render(envelope,{authorized:true}).ok],
    ['extra envelope field rejected',()=>!render({...envelope,approved:true}).ok],
    ['invalid image reference rejected',()=>!render({...envelope,blocks:[{type:'image',artifact_id:'https://example.test'}]}).ok],
    ['literal code not executed',()=>render().data.markdown.includes('    <script>literal</script>')],
    ['large input rejected',()=>handle(' '.repeat(1000001)).error==='INVALID_INPUT'],
    ['non-string input rejected',()=>handle({}).error==='INVALID_INPUT'],
    ['malformed read rejected',()=>!handle('{"schema":"new-sd-harness/1","op":"read","markdown":5}').ok],
    ['error response non-authoritative',()=>safe(handle('{'))],
    ['unverified read cannot establish receipt',()=>read(render({...envelope,state:'received'}).data.markdown).data.card.delivery==='unknown'],
    ['unknown remains unknown',()=>render({...envelope,state:'unknown'}).data.card.state==='unknown']
  ];
  return tests.map(([name,fn])=>({name,pass:fn()===true}));
}
const results=runHarnessTests(handleHarnessJSON);
for(const item of results) console.log(item.pass?'PASS':'FAIL',item.name);
console.log(results.filter(x=>x.pass).length+'/'+results.length);
if(results.some(x=>!x.pass)) throw Error('harness tests failed');
