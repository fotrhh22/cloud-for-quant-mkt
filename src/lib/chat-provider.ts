export const providerNames = ['gemini', 'openai', 'claude'] as const;
export type Provider = typeof providerNames[number];
export const CLAUDE_API_VERSION = '2026-10-21';
export function providerHeaders(provider:Provider,apiKey:string):Record<string,string>{
  if(!providerNames.includes(provider)||!apiKey||apiKey.length>4096||/[\r\n]/.test(apiKey))throw new ChatError(400,'Check your provider and API key.');
  if(provider==='gemini')return {'x-goog-api-key':apiKey};
  if(provider==='claude')return {'x-api-key':apiKey,'anthropic-version':CLAUDE_API_VERSION};
  return {Authorization:`Bearer ${apiKey}`};
}
export type ModelConnection = {provider:Provider;model:string;apiKey:string};
export type ChatStage='request'|'model_discovery'|'model_wait'|'model_stream'|'search'|'response';
export type ChatFailureDetails={category?:'model'|'search'|'connection'|'request'|'internal';code?:string;stage?:ChatStage;upstreamStatus?:number;timeoutKind?:'total'|'step'|'headers'|'first_chunk'|'chunk'|'tool'|'unknown';stageMs?:number};
export class ChatError extends Error {
  constructor(public status:number, message:string,public details:ChatFailureDetails={}){super(message);this.name='ChatError';}
}
// Only explicit transient HTTP failures are retried; never retry credentials,
// permissions, quota errors or ambiguous network failures.
export async function requestWithRetry(url:RequestInfo|URL,options:RequestInit,request:typeof fetch=fetch,wait:(ms:number)=>Promise<void>=ms=>new Promise(resolve=>setTimeout(resolve,ms)),onAttempt?:(event:{attempt:number;httpStatus:number;durationMs:number;retry:boolean})=>void){
 for(let attempt=0;;attempt++){
  const started=performance.now();
  let response:Response;
  try{response=await request(url,options);}catch(error){onAttempt?.({attempt:attempt+1,httpStatus:0,durationMs:Math.round(performance.now()-started),retry:false});throw error;}
  const retry=[502,503,504].includes(response.status)&&attempt<2;
  onAttempt?.({attempt:attempt+1,httpStatus:response.status,durationMs:Math.round(performance.now()-started),retry});
  if(!retry)return response;
  await response.body?.cancel();
  await wait(1000*2**attempt+Math.floor(Math.random()*250));
  options.signal?.throwIfAborted();
 }
}
export async function checkProviderResponse(response:Response,provider:Provider){
  if(!response.ok){
    // Use upstream text only for classification. Never expose/log the raw body.
    const failure=await response.json().catch(()=>({}));
    const message=String(failure.error?.message??'').toLowerCase();
    const reasons=(Array.isArray(failure.error?.details)?failure.error.details:[]).map((d:{reason?:string})=>d.reason);
    let reason='provider_unavailable';
    if(response.status===429)reason='quota_exceeded';
    else if(reasons.includes('API_KEY_INVALID')||/api key (?:not valid|invalid|expired)|invalid api key/.test(message))reason='invalid_api_key';
    else if(/location is not supported|country.*not supported|region.*not supported/.test(message))reason='unsupported_location';
    else if(provider==='claude'&&/workspace|organization.scoped/.test(message))reason='workspace_required';
    else if(provider==='claude'&&/credit balance|billing|payment/.test(message))reason='billing_required';
    else if(response.status===401)reason='authentication_failed';
    else if(response.status===403)reason='key_access_denied';
    else if(response.status===404)reason='model_not_found';
    else if(response.status===400)reason='invalid_request';
    console.warn('chat_provider_error',{provider,httpStatus:response.status,reason});
    const fail=(status:number,text:string)=>new ChatError(status,text,{category:'model',code:response.status>=500?'model_server_error':`model_${reason}`,upstreamStatus:response.status});
    if(reason==='invalid_api_key')throw fail(401,'The provider reports an invalid or expired API key. Replace the key in Connection settings, or ask the administrator to update the default Gemini key.');
    if(reason==='unsupported_location')throw fail(403,'Gemini rejected the server location. Use another provider or a supported hosting region.');
    if(reason==='workspace_required')throw fail(403,'Claude requires workspace access for this key. Use an API key scoped to your Claude Console workspace.');
    if(reason==='billing_required')throw fail(402,'Claude reports insufficient API credits or a billing restriction. Check API billing in Claude Console.');
    if(reason==='authentication_failed')throw fail(401,provider==='claude'?'Claude could not authenticate this key. Enter a Claude Console API key; a Claude chat subscription or another provider’s key cannot be used here.':'The provider could not authenticate this API key. Check the selected provider and replace the key.');
    if(reason==='key_access_denied')throw fail(403,provider==='claude'?'Claude denied access. Check the API key’s workspace permissions and model access in Claude Console.':'The provider denied access. Check API key restrictions and model permissions.');
    if(reason==='quota_exceeded')throw fail(429,'The provider quota or rate limit was reached. Please try again later.');
    if(reason==='model_not_found')throw fail(400,'The selected model was not found or is unavailable to this project.');
    if(reason==='invalid_request')throw fail(400,'The provider rejected the request settings. Please try another compatible chat model.');
    throw fail(response.status===503?503:502,`${provider==='gemini'?'Gemini':provider==='claude'?'Claude':'OpenAI'} returned a server error (HTTP ${response.status}). Please try again shortly.`);
  }
}
