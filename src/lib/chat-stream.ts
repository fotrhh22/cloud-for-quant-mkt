import { ANSWER_SCHEMA, jsonOutput } from './chat-schema';
import { ChatError, checkProviderResponse, parseModelJson, providerHeaders, requestWithRetry, type ModelConnection } from './chat-provider';
import { readSse, partialAnswer } from './chat-events';

export async function streamAnswer(connection:ModelConnection,system:string,input:unknown,onText:(text:string)=>void,signal?:AbortSignal,request:typeof fetch=fetch){
 const {provider,model,apiKey}=connection;
 if(!/^[a-zA-Z0-9][a-zA-Z0-9._:/-]{0,149}$/.test(model))throw new ChatError(400,'Invalid model name.');
 const headers={'Content-Type':'application/json',...providerHeaders(provider,apiKey)};
 const prompt=JSON.stringify(input);const gemini=provider==='gemini',claude=provider==='claude';
 if(gemini&&!/^[a-zA-Z0-9._-]+$/.test(model))throw new ChatError(400,'Invalid Gemini model name.');
 const url=gemini?`https://generativelanguage.googleapis.com/v1beta/models/${model}:streamGenerateContent?alt=sse`:claude?'https://api.anthropic.com/v1/messages':'https://api.openai.com/v1/responses';
 const body=gemini?{systemInstruction:{parts:[{text:system}]},contents:[{role:'user',parts:[{text:prompt}]}],generationConfig:{responseMimeType:'application/json',responseJsonSchema:ANSWER_SCHEMA,maxOutputTokens:3500,...(model.startsWith('gemini-3')?{thinkingConfig:{thinkingLevel:'low'}}:{})}}:claude?{model,system,messages:[{role:'user',content:prompt}],max_tokens:3500,stream:true,...jsonOutput(provider,ANSWER_SCHEMA)}:{model,instructions:system,input:prompt,max_output_tokens:3500,store:false,stream:true,...jsonOutput(provider,ANSWER_SCHEMA)};
 const deadline=AbortSignal.timeout(60000);const abort=signal?AbortSignal.any([deadline,signal]):deadline;
 let response:Response;
 try{response=await requestWithRetry(url,{method:'POST',headers,body:JSON.stringify(body),signal:abort,cache:'no-store'},request);}catch{throw new ChatError(504,'The model request timed out or could not connect. Please try again.');}
 await checkProviderResponse(response,provider);
 if(!response.body)throw new ChatError(502,'The model returned an empty stream.');
 let json='',last='',complete=false,claudeEnded=false;
 try{
  for await(const frame of readSse(response.body)){
   if(frame==='[DONE]')continue;
   const event=JSON.parse(frame);let delta='';
   if(event.error||event.type==='error'||event.type==='response.failed')throw new ChatError(502,'The model stream failed. Please try again.');
   if(gemini){
    const candidate=event.candidates?.[0];
    if(candidate?.finishReason){if(candidate.finishReason!=='STOP')throw new ChatError(502,'The model response was blocked or incomplete.');complete=true;}
    delta=(candidate?.content?.parts??[]).filter((p:{thought?:boolean})=>!p.thought).map((p:{text?:string})=>p.text??'').join('');
   }else if(claude){
    if(event.type==='content_block_delta'&&event.delta?.type==='text_delta')delta=event.delta.text??'';
    if(event.type==='message_delta'&&event.delta?.stop_reason)claudeEnded=event.delta.stop_reason==='end_turn';
    if(event.type==='message_stop')complete=claudeEnded;
   }else{
    if(event.type==='response.output_text.delta')delta=event.delta??'';
    if(event.type==='response.completed')complete=event.response?.status==='completed';
    if(event.type==='response.incomplete')throw new ChatError(502,'The model response was incomplete.');
   }
   json+=delta;if(json.length>120000)throw new ChatError(502,'The model response was too long.');
   const text=partialAnswer(json).slice(0,18000);if(text&&text!==last){last=text;onText(text);}
  }
 }catch(error){if(error instanceof ChatError)throw error;throw new ChatError(502,'The answer was interrupted. Please try again.');}
 if(!complete)throw new ChatError(502,'The answer stream ended before completion. Please try again.');
 return parseModelJson(json);
}
