export type Provider = 'gemini' | 'openai' | 'openrouter';
export type ModelConnection = {provider:Provider;model:string;apiKey:string};
export class ChatError extends Error {
  constructor(public status:number, message:string){super(message);}
}
export function parseModelJson(text:string):Record<string,unknown>{
  try{const value=JSON.parse(text.trim().replace(/^```(?:json)?\s*/, '').replace(/\s*```$/, ''));if(!value||typeof value!=='object'||Array.isArray(value))throw new Error();return value;}
  catch{throw new ChatError(502,'The model returned an unreadable response. Please try again.');}
}
export async function generateJson(connection:ModelConnection, system:string, input:unknown, maxTokens=2500, request:typeof fetch=fetch){
  const {provider,model,apiKey}=connection;
  if(!/^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,149}$/.test(model)||!apiKey||apiKey.length>4096||/[\r\n]/.test(apiKey))throw new ChatError(400,'Check your provider, model, and API key.');
  if(provider==='gemini'&&!/^[a-zA-Z0-9._-]+$/.test(model))throw new ChatError(400,'Invalid Gemini model name.');
  const gemini=provider==='gemini';
  const url=gemini?`https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent`:provider==='openai'?'https://api.openai.com/v1/chat/completions':'https://openrouter.ai/api/v1/chat/completions';
  const headers:Record<string,string>={'Content-Type':'application/json'};
  if(gemini)headers['x-goog-api-key']=apiKey;else headers.Authorization=`Bearer ${apiKey}`;
  const prompt=JSON.stringify(input);
  const body=gemini?{systemInstruction:{parts:[{text:system}]},contents:[{role:'user',parts:[{text:prompt}]}],generationConfig:{responseMimeType:'application/json',maxOutputTokens:maxTokens,...(model.startsWith('gemini-3')?{thinkingConfig:{thinkingLevel:'low'}}:{})}}:{model,messages:[{role:'system',content:system},{role:'user',content:prompt}],...(provider==='openai'?{max_completion_tokens:maxTokens}:{max_tokens:maxTokens})};
  let response:Response;
  try{response=await request(url,{method:'POST',headers,body:JSON.stringify(body),signal:AbortSignal.timeout(45000),cache:'no-store'});}
  catch{throw new ChatError(504,'The model request timed out or could not connect. Please try again.');}
  if(!response.ok){
    if(response.status===401||response.status===403)throw new ChatError(401,'The provider rejected the API key or model access.');
    if(response.status===429)throw new ChatError(429,'The provider quota or rate limit was reached. Please try again later.');
    if(response.status===400||response.status===404)throw new ChatError(400,'The selected model or request is not supported by this provider.');
    throw new ChatError(502,'The model provider is temporarily unavailable.');
  }
  const data=await response.json();
  if(gemini){
    const candidate=data.candidates?.[0];
    if(candidate?.finishReason!=='STOP')throw new ChatError(502,'The model response was blocked or incomplete.');
    return parseModelJson((candidate.content?.parts??[]).filter((p:{thought?:boolean})=>!p.thought).map((p:{text?:string})=>p.text??'').join(''));
  }
  if(data.choices?.[0]?.finish_reason!=='stop')throw new ChatError(502,'The model response was incomplete.');
  return parseModelJson(data.choices?.[0]?.message?.content??'');
}
