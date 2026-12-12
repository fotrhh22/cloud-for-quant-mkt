import { ChatError, checkProviderResponse, providerHeaders, type Provider } from './chat-provider';
export type ChatModel={id:string;name:string};
// Model-list APIs also return image/audio/embedding or agent-only models. Keep
// conventional text-chat models; the API response remains the source of IDs.
export function usableChatModel(provider:Provider,id:string,methods?:string[],lifecycle?:string){
 if(!/^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,149}$/.test(id))return false;
 if(lifecycle==='retired'||lifecycle==='shut_down')return false;
 if(provider==='claude')return id.startsWith('claude-');
 if(provider==='gemini')return id.startsWith('gemini-')&&Boolean(methods?.includes('generateContent'))&&!/image|audio|tts|live|embedding|robotics|computer/.test(id);
 return /^(gpt-|chatgpt-|o[1-9])/.test(id)&&!/audio|image|realtime|transcrib|tts|embedding|search|deep-research|computer|codex|moderation/.test(id);
}
export async function listChatModels(provider:Provider,apiKey:string,request:typeof fetch=fetch,signal?:AbortSignal):Promise<ChatModel[]>{
 const headers=providerHeaders(provider,apiKey);const found=new Map<string,ChatModel>();let cursor='';
 const timeout=AbortSignal.timeout(20000);const abort=signal?AbortSignal.any([signal,timeout]):timeout;
 for(let page=0;page<10;page++){
  const url=new URL(provider==='gemini'?'https://generativelanguage.googleapis.com/v1beta/models':provider==='claude'?'https://api.anthropic.com/v1/models':'https://api.openai.com/v1/models');
  if(provider==='gemini'){url.searchParams.set('pageSize','100');if(cursor)url.searchParams.set('pageToken',cursor);}
  if(provider==='claude'){url.searchParams.set('limit','100');if(cursor)url.searchParams.set('after_id',cursor);}
  let response:Response;try{response=await request(url.toString(),{headers,signal:abort,cache:'no-store'});}catch{throw new ChatError(504,'Could not load models from this provider. Please retry.');}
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
