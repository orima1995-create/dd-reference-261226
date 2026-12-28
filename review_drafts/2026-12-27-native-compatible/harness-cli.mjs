import { handleHarnessJSON } from './harness.mjs';
const MAX_BYTES=1000000;
const error = code => ({schema:'new-sd-harness/1',ok:false,view_only:true,authoritative:false,executable:false,error:code});
let output;
try {
  const parts=[];
  let bytes=0;
  for await (const chunk of process.stdin) {
    bytes+=chunk.length;
    if(bytes>MAX_BYTES) { output=error('INPUT_TOO_LARGE'); break; }
    parts.push(chunk);
  }
  if(!output) {
    const input=new TextDecoder('utf-8',{fatal:true}).decode(Buffer.concat(parts));
    output=handleHarnessJSON(input);
  }
} catch { output=error('INVALID_INPUT'); }
process.stdout.write(JSON.stringify(output)+'\n');
process.exitCode=output.ok?0:2;
