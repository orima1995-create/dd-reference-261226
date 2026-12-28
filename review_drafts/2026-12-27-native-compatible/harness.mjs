import { createBridge } from './bridge.mjs';

// Pure-data integration boundary. No network, identity, authorization, execution or delivery.
const bridge = createBridge();
const MAX_INPUT = 1000000;
const failure = code => ({schema:'new-sd-harness/1',ok:false,view_only:true,authoritative:false,executable:false,error:code});
const success = data => ({schema:'new-sd-harness/1',ok:true,view_only:true,authoritative:false,executable:false,data});
function exact(value,keys) {
  return value !== null && typeof value==='object' && Object.getPrototypeOf(value)===Object.prototype &&
    Object.keys(value).length===keys.length && keys.every(key=>Object.hasOwn(value,key));
}
export function handleHarnessJSON(input) {
  if(typeof input!=='string' || input.length>MAX_INPUT) return failure('INVALID_INPUT');
  let request;
  try { request=JSON.parse(input); } catch { return failure('INVALID_JSON'); }
  if(!request || request.schema!=='new-sd-harness/1') return failure('UNSUPPORTED_SCHEMA');
  try {
    if(request.op==='render' && exact(request,['schema','op','envelope'])) {
      // Never accept a receipt or an authority assertion from this generic input.
      const result=bridge.render(request.envelope);
      return success({type:'rendered',markdown:result.markdown,card:result.card});
    }
    if(request.op==='read' && exact(request,['schema','op','markdown']) && typeof request.markdown==='string') {
      const result=bridge.read(request.markdown);
      if(result.type!=='candidate') return success({type:'external_text'});
      return success({type:'candidate',envelope:result.envelope,card:result.card});
    }
    return failure('UNSUPPORTED_REQUEST');
  } catch { return failure('INVALID_ENVELOPE'); }
}
