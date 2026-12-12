import { jsonOutput, type JsonSchema } from './chat-schema';
export const providerNames = ['gemini', 'openai', 'claude'] as const;
export type Provider = typeof providerNames[number];
export const CLAUDE_API_VERSION = '2026-10-21';
export function providerHeaders(provider:Provider,apiKey:string):Record<string,string>{
  if(!providerNames.includes(provider)||!apiKey||apiKey.length>4096||/[\r\n]/.test(apiKey))throw new ChatError(400,'Check your provider and API key.');
  return provider==='gemini'?{'x-goog-api-key':apiKey}:{Authorization:`Bearer ${apiKey}`,...(provider==='claude'?{'anthropic-version':CLAUDE_API_VERSION}:{})};
}
export type ModelConnection = {provider:Provider;model:string;apiKey:string};
export class ChatError extends Error {
  constructor(public status:number, message:string){super(message);}
}
export function parseModelJson(text:string):Record<string,unknown>{
  try{const value=JSON.parse(text.trim().replace(/^```(?:json)?\s*/, '').replace(/\s*```$/, ''));if(!value||typeof value!=='object'||Array.isArray(value))throw new Error();return value;}
  catch{throw new ChatError(502,'The model returned an unreadable response. Please try again.');}
}
// Only explicit transient HTTP failures are retried; never retry credentials,
// permissions, quota errors or ambiguous network failures.
export async function requestWithRetry(url:string,options:RequestInit,request:typeof fetch=fetch,wait:(ms:number)=>Promise<void>=ms=>new Promise(resolve=>setTimeout(resolve,ms))){
 for(let attempt=0;;attempt++){
  const response=await request(url,options);
  if(![502,503,504].includes(response.status)||attempt>=2)return response;
  await response.body?.cancel();
  await wait(1000*2**attempt+Math.floor(Math.random()*250));
  options.signal?.throwIfAborted();
 }
}
export async function generateJson(connection:ModelConnection, system:string, input:unknown, maxTokens=2500, request:typeof fetch=fetch, signal?:AbortSignal, schema?:JsonSchema){
  const {provider,model,apiKey}=connection;
  if(!/^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,149}$/.test(model)||!apiKey||apiKey.length>4096||/[\r\n]/.test(apiKey))throw new ChatError(400,'Check your provider, model, and API key.');
  if(provider==='gemini'&&!/^[a-zA-Z0-9._-]+$/.test(model))throw new ChatError(400,'Invalid Gemini model name.');
  const gemini=provider==='gemini';const claude=provider==='claude';
  const url=gemini?`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`:claude?'https://api.anthropic.com/v1/messages':'https://api.openai.com/v1/responses';
  const headers:Record<string,string>={'Content-Type':'application/json',...providerHeaders(provider,apiKey)};
  const prompt=JSON.stringify(input);
  const body=gemini?{systemInstruction:{parts:[{text:system}]},contents:[{role:'user',parts:[{text:prompt}]}],generationConfig:{responseMimeType:'application/json',...(schema?{responseJsonSchema:schema}:{}),maxOutputTokens:maxTokens,...(model.startsWith('gemini-3')?{thinkingConfig:{thinkingLevel:'low'}}:{})}}:claude?{model,system,messages:[{role:'user',content:prompt}],max_tokens:maxTokens,...jsonOutput(provider,schema)}:{model,instructions:system,input:prompt,max_output_tokens:maxTokens,store:false,...jsonOutput(provider,schema)};
  let response:Response;
  try{response=await requestWithRetry(url,{method:'POST',headers,body:JSON.stringify(body),signal:signal?AbortSignal.any([signal,AbortSignal.timeout(45000)]):AbortSignal.timeout(45000),cache:'no-store'},request);}
  catch{throw new ChatError(504,'The model request timed out or could not connect. Please try again.');}
  await checkProviderResponse(response,provider);
  const data=await response.json();
  if(gemini){
    const candidate=data.candidates?.[0];
    if(candidate?.finishReason!=='STOP')throw new ChatError(502,'The model response was blocked or incomplete.');
    return parseModelJson((candidate.content?.parts??[]).filter((p:{thought?:boolean})=>!p.thought).map((p:{text?:string})=>p.text??'').join(''));
  }
  if(claude){
    if(data.stop_reason!=='end_turn')throw new ChatError(502,'The model response was incomplete.');
    return parseModelJson((data.content??[]).filter((p:{type:string})=>p.type==='text').map((p:{text?:string})=>p.text??'').join(''));
  }
  if(data.status!=='completed')throw new ChatError(502,'The model response was incomplete.');
  const text=(data.output??[]).flatMap((item:{content?:{type:string;text?:string}[]})=>item.content??[]).filter((p:{type:string})=>p.type==='output_text').map((p:{text?:string})=>p.text??'').join('');
  return parseModelJson(text);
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
    if(reason==='invalid_api_key')throw new ChatError(401,'The provider reports an invalid or expired API key. Replace the key in Connection settings, or ask the administrator to update the default Gemini key.');
    if(reason==='unsupported_location')throw new ChatError(403,'Gemini rejected the server location. Use another provider or a supported hosting region.');
    if(reason==='workspace_required')throw new ChatError(403,'Claude requires workspace access for this key. Use an API key scoped to your Claude Console workspace.');
    if(reason==='billing_required')throw new ChatError(402,'Claude reports insufficient API credits or a billing restriction. Check API billing in Claude Console.');
    if(reason==='authentication_failed')throw new ChatError(401,provider==='claude'?'Claude could not authenticate this key. Enter a Claude Console API key; a Claude chat subscription or another provider’s key cannot be used here.':'The provider could not authenticate this API key. Check the selected provider and replace the key.');
    if(reason==='key_access_denied')throw new ChatError(403,provider==='claude'?'Claude denied access. Check the API key’s workspace permissions and model access in Claude Console.':'The provider denied access. Check API key restrictions and model permissions.');
    if(reason==='quota_exceeded')throw new ChatError(429,'The provider quota or rate limit was reached. Please try again later.');
    if(reason==='model_not_found')throw new ChatError(400,'The selected model was not found or is unavailable to this project.');
    if(reason==='invalid_request')throw new ChatError(400,'The provider rejected the request settings. Please try another compatible chat model.');
    throw new ChatError(response.status===503?503:502,`${provider==='gemini'?'Gemini':provider==='claude'?'Claude':'OpenAI'} returned a server error (HTTP ${response.status}). Please try again shortly.`);
  }
}
