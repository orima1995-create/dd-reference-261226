function createBridge() {
  const kinds = ['message','status','approval','notification'];
  const states = ['normal','error','approval_wait','hold','unknown','planned','posted','received'];
  const mark = 'DD-NATIVE-BRIDGE-V1';
  const MAX = 500000;
  const own = (x, keys) => {
    if (!x || Object.getPrototypeOf(x) !== Object.prototype) throw Error('object required');
    const descriptors = Object.getOwnPropertyDescriptors(x);
    const names = Reflect.ownKeys(descriptors);
    if (names.length !== keys.length || !keys.every(k => Object.hasOwn(descriptors,k) && Object.hasOwn(descriptors[k],'value') && descriptors[k].enumerable)) throw Error('unexpected fields');
  };
  const literal = (x) => {
    if (typeof x !== 'string' || x.length > 8000 || /[\u0000-\u0008\u000B-\u001F\u007F-\u009F\u061C\u200E\u200F\u202A-\u202E\u2066-\u2069]/u.test(x)) throw Error('invalid text');
    return x;
  };
  const id = x => {
    if (typeof x !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/.test(x)) throw Error('invalid ID');
    return x;
  };
  const oneOf = (x, list) => {
    if (!list.includes(x)) throw Error('unknown enum');
    return x;
  };
  function normalize(e) {
    own(e,['event_id','case_id','kind','state','title','blocks']);
    if (!Array.isArray(e.blocks) || e.blocks.length>32 || Object.keys(e.blocks).length!==e.blocks.length) throw Error('invalid blocks');
    const blocks = Array.from(e.blocks,b=>{
      if (!b || !Object.hasOwn(b,'type')) throw Error('invalid block');
      switch(b.type) {
        case 'text': own(b,['type','text']); return {type:'text',text:literal(b.text)};
        case 'kv': own(b,['type','key','value']); return {type:'kv',key:literal(b.key),value:literal(b.value)};
        case 'image': own(b,['type','artifact_id']); return {type:'image',artifact_id:id(b.artifact_id)};
        case 'code': own(b,['type','code']); return {type:'code',code:literal(b.code)};
        case 'link': own(b,['type','label','url']); return {type:'link',label:literal(b.label),url:literal(b.url)};
        default: throw Error('unknown block');
      }
    });
    return {event_id:id(e.event_id),case_id:id(e.case_id),kind:oneOf(e.kind,kinds),state:oneOf(e.state,states),title:literal(e.title),blocks};
  }
  const hex = s => s.split('').map(c=>c.charCodeAt(0).toString(16).padStart(4,'0')).join('');
  const unhex = h => h.match(/.{4}/g).map(x=>String.fromCharCode(parseInt(x,16))).join('');
  const indent = s => s.split('\n').map(line=>'    '+line).join('\n');
  const section = (label, value) => '### '+label+'\n\n'+indent(value)+'\n\n';
  function confirmed(e, receipt) {
    if (receipt===undefined) return false;
    try {
      own(receipt,['event_id','case_id','status','receipt_id']);
      id(receipt.receipt_id);
      return receipt.event_id===e.event_id && receipt.case_id===e.case_id && receipt.status===e.state;
    } catch { return false; }
  }
  function card(e, receipt, candidate) {
    const deliveryState = e.state==='posted'||e.state==='received';
    const delivery = deliveryState ? (!candidate&&confirmed(e,receipt)?e.state:'unknown') : e.state==='planned'?'planned':'unknown';
    return {event_id:e.event_id,case_id:e.case_id,title:e.title,blocks:e.blocks.map(b=>({...b})),kind:e.kind,state:deliveryState?'normal':e.state,delivery,authoritative:false,executable:false,source:candidate?'unverified_candidate':'local_input'};
  }
  function markdown(e) {
    const h=hex(JSON.stringify(e));
    if (h.length>MAX) throw Error('envelope too large');
    let s='<!-- '+mark+':'+h+' -->\n\n# Display-only envelope (no authority)\n\n';
    s+=section('Event',e.event_id)+section('Case',e.case_id)+section('Kind',e.kind)+section('State',e.state==='posted'||e.state==='received'?'delivery unverified in this document':e.state)+section('Title',e.title);
    for (const b of e.blocks) {
      switch(b.type) {
        case 'text': s+=section('Text',b.text);break;
        case 'kv': s+=section('Key',b.key)+section('Value',b.value);break;
        case 'image': s+=section('Image reference only (artifact ID)',b.artifact_id);break;
        case 'code': s+=section('Code (literal)',b.code);break;
        case 'link': s+=section('Link label',b.label)+section('URL (literal, not fetched)',b.url);break;
      }
    }
    return s;
  }
  function render(e, receipt) {
    const n=normalize(e);
    return {markdown:markdown(n),card:card(n,receipt,false)};
  }
  function read(text) {
    if (typeof text !== 'string') throw Error('text required');
    const external = () => ({type:'external_text',text});
    if (text.length>MAX*2) return external();
    const prefix='<!-- '+mark+':';
    if (!text.startsWith(prefix)) return external();
    const stop=text.indexOf(' -->\n\n',prefix.length);
    if (stop<0) return external();
    const h=text.slice(prefix.length,stop);
    if (h.length>MAX || h.length%4!==0 || !/^[0-9a-f]+$/.test(h)) return external();
    try {
      const envelope=normalize(JSON.parse(unhex(h)));
      if (markdown(envelope)!==text) return external();
      return {type:'candidate',envelope,card:card(envelope,undefined,true)};
    } catch { return external(); }
  }
  return Object.freeze({render,read});
}

export { createBridge };
