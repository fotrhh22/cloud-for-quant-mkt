// Only public directory/research data belongs here. Never use for chat or keys.
import { getCloudflareContext } from '@opennextjs/cloudflare';
export class PublicDataError extends Error {
 constructor(public status:number,message:string){super(message);}
}
type Entry={expires:number;body:string};
const memory=new Map<string,Entry>();
const pending=new Map<string,Promise<string>>();
const MAX_ENTRIES=80,MAX_BYTES=8_000_000;
function remember(key:string,body:string,ttl:number){
 memory.delete(key);memory.set(key,{body,expires:Date.now()+ttl*1000});
 let bytes=0;for(const e of memory.values())bytes+=e.body.length;
 while(memory.size>MAX_ENTRIES||bytes>MAX_BYTES){const oldest=memory.keys().next().value!;bytes-=memory.get(oldest)!.body.length;memory.delete(oldest);}
}
export async function cachedPublicJson(request:Request,key:string,load:()=>Promise<unknown>,ttl=300):Promise<Response>{
 const started=performance.now();
 const headers=(hit:string)=>({'Content-Type':'application/json','Cache-Control':`public, max-age=60, s-maxage=${ttl}`,'X-Data-Cache':hit,'Server-Timing':`data;dur=${(performance.now()-started).toFixed(1)}`});
 const cached=memory.get(key);
 if(cached&&cached.expires>Date.now())return new Response(cached.body,{headers:headers('memory')});
 memory.delete(key);
 // Workers Cache API persists beyond a single isolate without requiring R2/KV.
 let edge:Cache|undefined;let waitUntil:((task:Promise<unknown>)=>void)|undefined;
 const cacheRequest=new Request(new URL('/__public_data_cache/v2/'+encodeURIComponent(key),request.url),{method:'GET'});
 try{const {ctx}=getCloudflareContext<Record<string,unknown>,{waitUntil(task:Promise<unknown>):void}>();waitUntil=ctx.waitUntil.bind(ctx);edge=(globalThis.caches as CacheStorage&{default?:Cache})?.default;}catch{}
 if(edge){try{const hit=await edge.match(cacheRequest);if(hit){const body=await hit.text();remember(key,body,Math.min(ttl,60));return new Response(body,{headers:headers('edge')});}}catch{edge=undefined;}}
 let task=pending.get(key);
 if(!task){task=load().then(value=>JSON.stringify(value));pending.set(key,task);}
 try{
  const body=await task;remember(key,body,ttl);
  if(edge){const write=edge.put(cacheRequest,new Response(body,{headers:{'Content-Type':'application/json','Cache-Control':`public, max-age=${ttl}`}})).catch(()=>{});waitUntil?.(write);}
  return new Response(body,{headers:headers('miss')});
 }catch(error){
  const status=error instanceof PublicDataError?error.status:503;
  return Response.json({error:error instanceof PublicDataError?error.message:'Data temporarily unavailable. Please try again.'},{status,headers:{'Cache-Control':'no-store'}});
 }finally{if(pending.get(key)===task)pending.delete(key);}
}
