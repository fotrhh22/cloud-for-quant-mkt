import { ChatError, providerNames, type Provider } from '@/lib/chat-provider';
import { listChatModels, representativeModels } from '@/lib/chat-models';
import { isAllowedChatOrigin } from '@/lib/chat-origin';
export const dynamic='force-dynamic';
const headers={'Cache-Control':'no-store'};
export async function POST(request:Request){
 try{
  if(!isAllowedChatOrigin(request))throw new ChatError(403,'Use the model selector from this website.');
  if(Number(request.headers.get('content-length')??0)>8000)throw new ChatError(413,'Invalid model-list request.');
  const raw=await request.text();if(raw.length>8000)throw new ChatError(413,'Invalid model-list request.');
  let body;try{body=JSON.parse(raw);}catch{throw new ChatError(400,'Invalid model-list request.');}
  if(!body||!providerNames.includes(body.provider)||typeof body.apiKey!=='string')throw new ChatError(400,'Choose a provider and enter your API key.');
  const models=await listChatModels(body.provider as Provider,body.apiKey.trim(),fetch,request.signal);
  return Response.json({models:representativeModels(body.provider as Provider,models)},{headers});
 }catch(error){
  if(error instanceof ChatError)return Response.json({error:error.message},{status:error.status,headers});
  return Response.json({error:'Could not load the available models. Please try again.'},{status:502,headers});
 }
}
