import { DEFAULT_GEMINI_MODEL } from '@/lib/chat-defaults';
import { listChatModels, representativeModels } from '@/lib/chat-models';
import { familyModel } from '@/lib/chat-model-families';
import { isAllowedChatOrigin } from '@/lib/chat-origin';
import { getCloudflareContext } from '@opennextjs/cloudflare';
import { ChatError, providerNames, type ModelConnection, type Provider } from '@/lib/chat-provider';
import { runResearchAgent } from '@/lib/chat-agent';
import { ChatDiagnostics, chatFailure } from '@/lib/chat-diagnostics';
export const dynamic='force-dynamic';
const headers={'Cache-Control':'no-store','X-Chat-Retry-Policy':'single-pre-response'};
const localRequests=new Map<string,{count:number;until:number}>();
async function allowRequest(request:Request){
 const ip=request.headers.get('cf-connecting-ip')??'local';
 try{
  const env=getCloudflareContext().env as unknown as {AI_RATE_LIMITER?:{limit:(input:{key:string})=>Promise<{success:boolean}>}};
  if(env.AI_RATE_LIMITER)return (await env.AI_RATE_LIMITER.limit({key:ip})).success;
 }catch{/* Standard Next.js development has no Cloudflare binding. */}
 const now=Date.now();if(localRequests.size>1000)for(const [key,v] of localRequests)if(v.until<now)localRequests.delete(key);
 const old=localRequests.get(ip);const item=old&&old.until>now?old:{count:0,until:now+60000};item.count++;localRequests.set(ip,item);return item.count<=6;
}
export async function GET(){return Response.json({defaultAvailable:Boolean(process.env.GEMINI_API_KEY),defaultModel:process.env.GEMINI_CHAT_MODEL?.trim()||DEFAULT_GEMINI_MODEL},{headers});}
export async function POST(request:Request){
 const trace=new ChatDiagnostics(undefined);
 try{
  if(!isAllowedChatOrigin(request))throw new ChatError(403,'Use the chat from this website.');
  if(Number(request.headers.get('content-length')??0)>40000)throw new ChatError(413,'The conversation is too long.');
  const raw=await request.text();if(raw.length>40000)throw new ChatError(413,'The conversation is too long.');
  let body;try{body=JSON.parse(raw);}catch{throw new ChatError(400,'Invalid chat request.');}
  if(!body||!['default','custom'].includes(body.mode)||!Array.isArray(body.messages)||body.messages.length<1||body.messages.length>9||body.messages.some((m:{role?:string;content?:string})=>!m||!['user','assistant'].includes(m.role??'')||typeof m.content!=='string'||m.content.length>6000)||body.messages.at(-1)?.role!=='user')throw new ChatError(400,'Invalid chat request.');
  const connection:ModelConnection=body.mode==='default'?{provider:'gemini',model:process.env.GEMINI_CHAT_MODEL?.trim()||DEFAULT_GEMINI_MODEL,apiKey:(process.env.GEMINI_API_KEY||'').trim()}:{provider:body.provider as Provider,model:typeof body.model==='string'?body.model:'',apiKey:typeof body.apiKey==='string'?body.apiKey.trim():''};
  if(!providerNames.includes(connection.provider))throw new ChatError(400,'Unsupported provider.');
  trace.setProvider(connection.provider);
  if(!connection.apiKey)throw new ChatError(body.mode==='default'?503:400,body.mode==='default'?'Default Gemini is not configured on this server. Use your own key or ask the administrator to add GEMINI_API_KEY.':'Enter your API key.');
  if(!process.env.DATABASE_URL)throw new ChatError(503,'The research database is not configured.');
  if(!await allowRequest(request))throw new ChatError(429,'Please wait a minute before sending another question.');
  const conversation=body.messages.map((m:{role:string;content:string})=>({role:m.role,content:m.content}));
  const abort=new AbortController();const signal=AbortSignal.any([request.signal,abort.signal]);
  const encoder=new TextEncoder();let closed=false;
  const disconnected=()=>{abort.abort();trace.failure(chatFailure(signal.reason,{stage:trace.snapshot().stage,signal}));};
  request.signal.addEventListener('abort',disconnected,{once:true});
  if(request.signal.aborted)disconnected();
  const stream=new ReadableStream<Uint8Array>({
   start(controller){void (async()=>{
    const started=performance.now();
    const emit=(event:Record<string,unknown>)=>{if(!closed&&!signal.aborted){try{controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));}catch{closed=true;disconnected();}}};
    try{
     emit({type:'status',text:'Understanding your question…'});
     if(body.mode==='custom'&&connection.model.startsWith('family:')){
      trace.begin('model_discovery');
      const models=representativeModels(connection.provider,await listChatModels(connection.provider,connection.apiKey,fetch,signal));
      const selected=models.find(model=>familyModel(model.name)===connection.model);
      if(!selected)throw new ChatError(400,'This model family is not available for your API key. Choose another model.');
      connection.model=selected.id;
     }
     const result=await runResearchAgent({connection,conversation,signal,emit,siteDefault:body.mode==='default',diagnostics:trace});
     const {timing,...answer}=result;
     trace.begin('response');
     emit({type:'done',...answer,provider:connection.provider,model:trace.activeModel??connection.model,requestId:trace.requestId});
     if(!signal.aborted)trace.success();
     console.info('chat_timing',{request_id:trace.requestId,provider:connection.provider,...timing,total_ms:Math.round(performance.now()-started)});
    }catch(error){
     const failure=chatFailure(error,{stage:trace.snapshot().stage,signal});trace.failure(failure);
     if(!signal.aborted)emit({type:'error',...trace.publicFailure(failure)});
    }finally{request.signal.removeEventListener('abort',disconnected);if(!closed){closed=true;controller.close();}}
   })();},
   cancel(){closed=true;disconnected();},
  });
  return new Response(stream,{headers:{'Content-Type':'text/event-stream; charset=utf-8','Cache-Control':'no-store, no-transform','X-Accel-Buffering':'no','X-Chat-Request-ID':trace.requestId,'X-Chat-Retry-Policy':body.mode==='default'?'gemini-fallback':'single-pre-response'}});
 }catch(error){
  const failure=chatFailure(error,{stage:trace.snapshot().stage,signal:request.signal});trace.failure(failure);
  return Response.json(trace.publicFailure(failure),{status:failure.status,headers:{...headers,'X-Chat-Request-ID':trace.requestId}});
 }
}
