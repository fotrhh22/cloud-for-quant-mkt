import { listChatModels, representativeModels } from '@/lib/chat-models';
import { familyModel } from '@/lib/chat-model-families';
import { isAllowedChatOrigin } from '@/lib/chat-origin';
import { getCloudflareContext } from '@opennextjs/cloudflare';
import { ChatError, providerNames, type ModelConnection, type Provider } from '@/lib/chat-provider';
import { runResearchAgent } from '@/lib/chat-agent';
export const dynamic='force-dynamic';
const headers={'Cache-Control':'no-store'};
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
export async function GET(){return Response.json({defaultAvailable:Boolean(process.env.GEMINI_API_KEY),defaultModel:process.env.GEMINI_CHAT_MODEL||'gemini-3.8-flash'},{headers});}
export async function POST(request:Request){
 try{
  if(!isAllowedChatOrigin(request))throw new ChatError(403,'Use the chat from this website.');
  if(Number(request.headers.get('content-length')??0)>40000)throw new ChatError(413,'The conversation is too long.');
  const raw=await request.text();if(raw.length>40000)throw new ChatError(413,'The conversation is too long.');
  let body;try{body=JSON.parse(raw);}catch{throw new ChatError(400,'Invalid chat request.');}
  if(!body||!['default','custom'].includes(body.mode)||!Array.isArray(body.messages)||body.messages.length<1||body.messages.length>9||body.messages.some((m:{role?:string;content?:string})=>!m||!['user','assistant'].includes(m.role??'')||typeof m.content!=='string'||m.content.length>6000)||body.messages.at(-1)?.role!=='user')throw new ChatError(400,'Invalid chat request.');
  const connection:ModelConnection=body.mode==='default'?{provider:'gemini',model:process.env.GEMINI_CHAT_MODEL||'gemini-3.8-flash',apiKey:(process.env.GEMINI_API_KEY||'').trim()}:{provider:body.provider as Provider,model:typeof body.model==='string'?body.model:'',apiKey:typeof body.apiKey==='string'?body.apiKey.trim():''};
  if(!providerNames.includes(connection.provider))throw new ChatError(400,'Unsupported provider.');
  if(!connection.apiKey)throw new ChatError(body.mode==='default'?503:400,body.mode==='default'?'Default Gemini is not configured on this server. Use your own key or ask the administrator to add GEMINI_API_KEY.':'Enter your API key.');
  if(!process.env.DATABASE_URL)throw new ChatError(503,'The research database is not configured.');
  if(!await allowRequest(request))throw new ChatError(429,'Please wait a minute before sending another question.');
  const conversation=body.messages.map((m:{role:string;content:string})=>({role:m.role,content:m.content}));
  const abort=new AbortController();const signal=AbortSignal.any([request.signal,abort.signal]);
  const encoder=new TextEncoder();let closed=false;
  const stream=new ReadableStream<Uint8Array>({
   async start(controller){
    const started=performance.now();
    const emit=(event:Record<string,unknown>)=>{if(!closed&&!signal.aborted)controller.enqueue(encoder.encode(`data: ${JSON.stringify(event)}\n\n`));};
    try{
     emit({type:'status',text:'Understanding your question…'});
     if(body.mode==='custom'&&connection.model.startsWith('family:')){
      const models=representativeModels(connection.provider,await listChatModels(connection.provider,connection.apiKey,fetch,signal));
      const selected=models.find(model=>familyModel(model.name)===connection.model);
      if(!selected)throw new ChatError(400,'This model family is not available for your API key. Choose another model.');
      connection.model=selected.id;
     }
     const result=await runResearchAgent({connection,conversation,signal,emit});
     const {timing,...answer}=result;
     emit({type:'done',...answer,provider:connection.provider,model:connection.model});
     console.info('chat_timing',{provider:connection.provider,...timing,total_ms:Math.round(performance.now()-started)});
    }catch(error){
     if(!signal.aborted)emit({type:'error',error:error instanceof ChatError?error.message:'The research assistant is temporarily unavailable. Please try again.'});
    }finally{if(!closed){closed=true;controller.close();}}
   },
   cancel(){closed=true;abort.abort();},
  });
  return new Response(stream,{headers:{'Content-Type':'text/event-stream; charset=utf-8','Cache-Control':'no-store, no-transform','X-Accel-Buffering':'no'}});
 }catch(error){
  if(error instanceof ChatError)return Response.json({error:error.message},{status:error.status,headers});
  // Never return raw database/provider exceptions, request bodies or API keys.
  return Response.json({error:'The research assistant is temporarily unavailable. Please try again.'},{status:503,headers});
 }
}
