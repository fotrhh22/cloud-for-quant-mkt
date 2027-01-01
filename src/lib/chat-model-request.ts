import { ChatError } from './chat-provider';
import { chatFailure, type ChatDiagnostics } from './chat-diagnostics';

export const MODEL_HEADERS_TIMEOUT_MS=65000;
// Inspect only native JSON payload structure; never return/log its contents.
export function modelInputSize(body:BodyInit|null|undefined){
 const text=typeof body==='string'?body:'';let data:Record<string,unknown>={};
 try{data=JSON.parse(text);}catch{/* No content logging for unexpected bodies. */}
 const messages=data.contents??data.messages??data.input;
 let toolResults=0,toolResultChars=0;
 function walk(value:unknown){
  if(!value||typeof value!=='object')return;
  if(Array.isArray(value)){value.forEach(walk);return;}
  const row=value as Record<string,unknown>;
  if(row.functionResponse&&typeof row.functionResponse==='object'){
   toolResults++;toolResultChars+=JSON.stringify((row.functionResponse as Record<string,unknown>).response??null).length;return;
  }
  if(row.type==='tool_result'||row.type==='function_call_output'){
   toolResults++;const result=row.type==='tool_result'?row.content:row.output;
   toolResultChars+=typeof result==='string'?result.length:JSON.stringify(result??null).length;return;
  }
  Object.values(row).forEach(walk);
 }
 walk(messages);
 return{bodyChars:text.length,bodyBytes:new TextEncoder().encode(text).length,messages:Array.isArray(messages)?messages.length:0,
  toolResults,toolResultChars,toolSchemaBytes:new TextEncoder().encode(JSON.stringify(data.tools??[])).length};
}

// Retry only before response headers exist: no tool calls or answer chunks from
// this attempt have been consumed. The original serialized body is reused.
export async function requestModel(input:RequestInfo|URL,init:RequestInit,request:typeof fetch=fetch,trace?:ChatDiagnostics,
 {headersTimeoutMs=MODEL_HEADERS_TIMEOUT_MS,retryOnce=true,onRetry,wait=(ms:number)=>new Promise<void>(resolve=>setTimeout(resolve,ms))}:{headersTimeoutMs?:number;retryOnce?:boolean;onRetry?:()=>void;wait?:(ms:number)=>Promise<void>}={}){
 const size=modelInputSize(init.body);trace?.modelInput(size);
 for(let attempt=1;attempt<=2;attempt++){
  init.signal?.throwIfAborted();
  const started=performance.now(),deadline=new AbortController();
  const timer=setTimeout(()=>deadline.abort(new DOMException('Provider response headers deadline exceeded','TimeoutError')),headersTimeoutMs);
  const signal=init.signal?AbortSignal.any([init.signal,deadline.signal]):deadline.signal;
  let response:Response;
  try{response=await request(input,{...init,signal});}
  catch(error){
   const timedOut=deadline.signal.aborted&&!init.signal?.aborted;
   const failure=timedOut?new ChatError(504,'The model provider did not start a response in time. Please try again.',{category:'model',code:'model_timeout',stage:'model_wait',timeoutKind:'headers'}):chatFailure(init.signal?.aborted?init.signal.reason:error,{stage:trace?.snapshot().stage??'model_wait'});
   const retry=retryOnce&&attempt===1&&!init.signal?.aborted&&(timedOut||failure.details.code==='model_timeout'||failure.details.category==='connection'||error instanceof TypeError);
   trace?.providerAttempt({attempt,httpStatus:0,durationMs:Math.round(performance.now()-started),retry});
   if(!retry)throw failure;
   trace?.modelRetry(timedOut||failure.details.code==='model_timeout'?'response_headers_timeout':'provider_connection_failed',size.toolResults);onRetry?.();
   continue;
  }finally{clearTimeout(timer);}
  const retry=retryOnce&&attempt===1&&[502,503,504].includes(response.status)&&!init.signal?.aborted;
  trace?.providerAttempt({attempt,httpStatus:response.status,durationMs:Math.round(performance.now()-started),retry});
  if(!retry)return response;
  await response.body?.cancel();trace?.modelRetry(`provider_http_${response.status}`,size.toolResults);onRetry?.();
  await wait(1000);init.signal?.throwIfAborted();
 }
 throw new ChatError(502,'The model request could not complete.',{category:'model',code:'model_failed'});
}
