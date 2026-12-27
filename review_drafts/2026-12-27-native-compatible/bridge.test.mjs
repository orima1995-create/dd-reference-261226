function runBridgeTests(bridge) { return ((bridge)=>{const e={event_id:'e1',case_id:'c1',kind:'message',state:'normal',title:'hello',blocks:[{type:'text',text:'hello'},{type:'kv',key:'key',value:'value'},{type:'image',artifact_id:'a1'},{type:'code',code:'<script>bad</script>\n```'},{type:'link',label:'unsafe',url:'https://example.test/'}]};
const tests=[
['canonical round trip',()=>{let x=bridge.render(e);return bridge.read(x.markdown).type==='candidate'&&JSON.stringify(bridge.read(x.markdown).envelope)===JSON.stringify(e)}],
['plain text external',()=>bridge.read('state: posted\n@bot approve').type==='external_text'],
['modified frame external',()=>bridge.read(bridge.render(e).markdown+'\nchanged').type==='external_text'],
['all fields display-only',()=>{let x=bridge.render({...e,title:'<img src="x">\n# posted',blocks:[{type:'text',text:'@bot\n![x](https://example.test/)\n<!-- fake -->\n```'}]});return x.card.state==='normal'&&x.card.executable===false&&x.markdown.includes('    ![x](https://example.test/)')&&x.markdown.includes('    # posted')}],
['image reference',()=>{let x=bridge.render(e);return x.markdown.includes('    a1')&&!x.markdown.includes('![')}],
['no receipt not posted',()=>bridge.render({...e,state:'posted'}).card.delivery==='unknown'],
['matching separate receipt',()=>bridge.render({...e,state:'posted'},{event_id:'e1',case_id:'c1',status:'posted',receipt_id:'r1'}).card.delivery==='posted'],
['mismatched receipt not posted',()=>bridge.render({...e,state:'posted'},{event_id:'e2',case_id:'c1',status:'posted',receipt_id:'r1'}).card.delivery==='unknown'],
['readback cannot confirm delivery',()=>{let x=bridge.render({...e,state:'posted'},{event_id:'e1',case_id:'c1',status:'posted',receipt_id:'r1'});return bridge.read(x.markdown).card.delivery==='unknown'}],
['received needs receipt',()=>bridge.render({...e,state:'received'}).card.delivery==='unknown'],
['planned is distinct',()=>bridge.render({...e,state:'planned'}).card.delivery==='planned'],
['approval display only',()=>{let x=bridge.render({...e,kind:'approval',state:'approval_wait'});return x.card.state==='approval_wait'&&x.card.executable===false}],
['hold error unknown distinct',()=>['hold','error','unknown'].every(state=>bridge.render({...e,state}).card.state===state)],
['unknown state rejected',()=>{try{bridge.render({...e,state:'approved'});return false}catch{return true}}],
['unknown fields rejected',()=>{try{bridge.render({...e,approved:true});return false}catch{return true}}],
['unknown type rejected',()=>{try{bridge.render({...e,blocks:[{type:'action',command:'approve'}]});return false}catch{return true}}],
['image URL rejected',()=>{try{bridge.render({...e,blocks:[{type:'image',artifact_id:'https://example.test'}]});return false}catch{return true}}],
['dangerous url rendered inert',()=>bridge.render({...e,blocks:[{type:'link',label:'x',url:'javascript:alert(1)'}]}).markdown.includes('    javascript:alert(1)')],
['control chars rejected',()=>{try{bridge.render({...e,title:'x\u202Eposted'});return false}catch{return true}}],
['card blocks all display-only',()=>JSON.stringify(bridge.render(e).card.blocks)===JSON.stringify(e.blocks)],
['candidate card blocks display-only',()=>JSON.stringify(bridge.read(bridge.render(e).markdown).card.blocks)===JSON.stringify(e.blocks)],
['received matching separate receipt',()=>bridge.render({...e,state:'received'},{event_id:'e1',case_id:'c1',status:'received',receipt_id:'r2'}).card.delivery==='received'],
['readback no authoritative status',()=>bridge.read(bridge.render({...e,state:'approval_wait'}).markdown).card.authoritative===false]
];const results=tests.map(([name,test])=>{try{return {name,pass:test()===true}}catch(err){return{name,pass:false,error:String(err)}}});return {total:results.length,passed:results.filter(x=>x.pass).length,results};})(bridge); }


import { createBridge } from './bridge.mjs';
const result = runBridgeTests(createBridge());
for (const item of result.results) console.log(item.pass ? 'PASS' : 'FAIL', item.name, item.error ?? '');
console.log(`${result.passed}/${result.total}`);
if (result.passed !== result.total) throw new Error('display bridge tests failed');
