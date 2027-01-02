import { chatFailure } from './chat-diagnostics';
import { modelFamilies } from './chat-model-families';
import { ChatError, checkProviderResponse, providerHeaders, requestWithRetry, type Provider } from './chat-provider';
export type ChatModel={id:string;name:string};
// Model-list APIs also return image/audio/embedding or agent-only models. Keep
// conventional text-chat models; the API response remains the source of IDs.
export function usableChatModel(provider:Provider,id:string,methods?:string[],lifecycle?:string){
 if(!/^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,149}$/.test(id))return false;
 if(lifecycle==='retired'||lifecycle==='shut_down')return false;
 if(provider==='claude')return id.startsWith('claude-');
 if(provider==='gemini')return id.startsWith('gemini-')&&Boolean(methods?.includes('generateContent'))&&!/image|audio|tts|live|embedding|robotics|computer|transcrib|customtools|nano-banana/.test(id);
 return /^(gpt-|chatgpt-|o[1-9])/.test(id)&&!/audio|image|realtime|transcrib|tts|embedding|search|deep-research|computer|codex|moderation/.test(id);
}
export async function listChatModels(provider:Provider,apiKey:string,request:typeof fetch=fetch,signal?:AbortSignal):Promise<ChatModel[]>{
 const headers=providerHeaders(provider,apiKey);const found=new Map<string,ChatModel>();let cursor='';
 const timeout=AbortSignal.timeout(20000);const abort=signal?AbortSignal.any([signal,timeout]):timeout;
 for(let page=0;page<10;page++){
  const url=new URL(provider==='gemini'?'https://generativelanguage.googleapis.com/v1beta/models':provider==='claude'?'https://api.anthropic.com/v1/models':'https://api.openai.com/v1/models');
  if(provider==='gemini'){url.searchParams.set('pageSize','100');if(cursor)url.searchParams.set('pageToken',cursor);}
  if(provider==='claude'){url.searchParams.set('limit','100');if(cursor)url.searchParams.set('after_id',cursor);}
  let response:Response;try{response=await requestWithRetry(url.toString(),{headers,signal:abort,cache:'no-store',redirect:'manual'},request);}catch(error){throw chatFailure(abort.aborted?abort.reason:error,{stage:'model_discovery',signal});}
  await checkProviderResponse(response,provider);
  const data=await response.json();const rows=provider==='gemini'?data.models:data.data;
  if(!Array.isArray(rows))throw new ChatError(502,'The provider returned an unreadable model list.');
  for(const row of rows){
   const id=provider==='gemini'?String(row.name??'').replace(/^models\//,''):String(row.id??'');
   if(usableChatModel(provider,id,row.supportedGenerationMethods,row.lifecycle))found.set(id,{id,name:String(row.displayName??row.display_name??id).slice(0,160)});
  }
  const next=provider==='gemini'?data.nextPageToken:provider==='claude'&&data.has_more?data.last_id:null;
  if(!next)return [...found.values()].sort((a,b)=>a.name.localeCompare(b.name,undefined,{numeric:true}));
  if(typeof next!=='string'||next===cursor)throw new ChatError(502,'The provider returned an incomplete model list. Please retry.');
  cursor=next;
 }
 throw new ChatError(502,'The provider model list is too large to load completely.');
}

// Keep one current model per visible family. IDs always come from the provider.
export function representativeModels(provider:Provider,models:ChatModel[]):ChatModel[]{
 return modelFamilies[provider].flatMap(name=>{
  const candidates=models.filter(model=>{
   const text=`${model.id} ${model.name}`.toLowerCase().replaceAll('_','-');
   if(name==='Flash')return /flash/.test(text)&&!/flash[ -]?lite/.test(text);
   if(name==='Flash Lite')return /flash[ -]?lite/.test(text);
   return new RegExp(`\\b${name.toLowerCase()}\\b`).test(text);
  });
  candidates.sort((a,b)=>{
   const versions=(m:ChatModel)=>(m.id.match(/\d+/g)??[]).map(Number).filter(n=>n<10000);
   const av=versions(a),bv=versions(b);
   for(let i=0;i<Math.max(av.length,bv.length);i++){const d=(bv[i]??0)-(av[i]??0);if(d)return d;}
   const preview=(id:string)=>Number(/preview|experimental|exp-|latest/.test(id));
   return preview(a.id)-preview(b.id)||a.id.length-b.id.length||a.id.localeCompare(b.id);
  });
  return candidates.length?[{id:candidates[0].id,name}]:[];
 });
}
