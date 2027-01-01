import { ChatError, type ChatStage, type Provider } from './chat-provider';

export type DiagnosticRecord=Record<string,string|number|boolean|undefined>;
type Sink=(record:DiagnosticRecord)=>void;
const stageLabels:Record<ChatStage,string>={request:'Request',model_discovery:'Model selection',model_wait:'Model response',model_stream:'Model response stream',search:'Database search',response:'Answer delivery'};

const sdkCodes = new Map([
 ['AI_JSONParseError','model_json_parse'], ['AI_TypeValidationError','model_schema'],
 ['AI_InvalidResponseDataError','model_invalid_response'], ['AI_InvalidStreamPartError','model_invalid_stream'],
 ['AI_StreamProviderError','model_stream_error'], ['AI_APICallError','model_api_error'],
 ['AI_NoContentGeneratedError','model_empty'], ['AI_EmptyResponseBodyError','model_empty'],
 ['AI_InvalidToolInputError','model_invalid_tool_input'], ['AI_NoSuchToolError','model_unknown_tool'],
 ['AI_ToolChoiceViolationError','model_tool_choice_violation'], ['AI_InvalidPromptError','sdk_prompt'],
 ['AI_MessageConversionError','sdk_message_conversion'], ['AI_InvalidArgumentError','sdk_argument'],
 ['AI_UnsupportedFunctionalityError','sdk_unsupported'], ['AI_RetryError','sdk_retry'],
]);
const safeNames=new Set([...sdkCodes.keys(),'TypeError','Error','SyntaxError','TimeoutError','AbortError','ChatError','ZodError']);
function errorNames(error:unknown){
 const names:string[]=[];
 for(let i=0;i<8&&error&&typeof error==='object';i++){
  const item=error as {name?:unknown;cause?:unknown;lastError?:unknown};
  names.push(typeof item.name==='string'&&safeNames.has(item.name)?item.name:'unknown');
  error=item.lastError??item.cause;
 }
 return names;
}

// Raw exception messages, provider bodies, prompts, tool arguments and keys
// must never be sent to this logger. Its public methods accept metadata only.
export class ChatDiagnostics{
 readonly requestId=crypto.randomUUID();
 private started=performance.now();private stageStarted=this.started;
 private stage:ChatStage='request';private stepStarted=this.started;private step=0;private sequence=0;private ended=false;
 private active=new Map<number,{tool:string;started:number}>();
 constructor(private provider:Provider|undefined,private sink:Sink=record=>console.info('chat_diagnostic',record)){
  this.write('request_start');
 }
 setProvider(provider:Provider){this.provider=provider;}
 begin(stage:ChatStage,step=this.step){if(step!==this.step){this.stepStarted=performance.now();this.lastProviderStatus=undefined;}this.stage=stage;this.stageStarted=performance.now();this.step=step;this.write('stage_start');}
 snapshot(){
  const active=[...this.active.values()].at(-1);
  return{stage:active?'search' as const:this.stage,stage_ms:Math.round(performance.now()-(active?.started??this.stageStarted)),step:this.step,step_ms:Math.round(performance.now()-this.stepStarted),tool:active?.tool};
 }
 startTool(tool:string){const id=++this.sequence;this.active.set(id,{tool,started:performance.now()});this.write('tool_start');return id;}
 endTool(id:number,outcome:'success'|'rejected'|'error',error?:ChatError){
  const active=this.active.get(id);if(!active)return;
  const duration=Math.round(performance.now()-active.started);
  if(error)error.details={...error.details,stage:'search',stageMs:duration};
  this.write('tool_end',{stage:'search',stage_ms:duration,tool:active.tool,outcome,category:error?.details.category,code:error?.details.code,timeout_kind:error?.details.timeoutKind});
  this.active.delete(id);
 }
 activeModel?:string;
 lastProviderStatus?:number;
 sdkFailure(error:unknown, failure:ChatError, emitted:boolean, retryModel?:string){
  if(failure.details.category==='search'||failure.details.code==='client_disconnected')return;
  this.write('sdk_failure',{model:this.activeModel,upstream_status:this.lastProviderStatus,
   code:failure.details.code,exception_chain:errorNames(error).join('>')||'unknown',
   text_emitted:emitted,retry_model:retryModel});
 }
 modelRoute(model:string,gateway:boolean,fallbackIndex:number){
  this.activeModel=model;this.lastProviderStatus=undefined;
  this.write('model_route',{model,gateway,fallback_index:fallbackIndex});
 }
 providerAttempt(event:{attempt:number;httpStatus:number;durationMs:number;retry:boolean}){
  this.lastProviderStatus=event.httpStatus;
  this.write('provider_attempt',{attempt:event.attempt,http_status:event.httpStatus||undefined,network_error:event.httpStatus===0,attempt_ms:event.durationMs,retry:event.retry});
 }
 modelInput(size:{bodyChars:number;bodyBytes:number;messages:number;toolResults:number;toolResultChars:number;toolSchemaBytes:number}){
  this.write('model_input',{request_body_chars:size.bodyChars,request_body_bytes:size.bodyBytes,message_count:size.messages,tool_results:size.toolResults,tool_result_chars:size.toolResultChars,tool_schema_bytes:size.toolSchemaBytes});
 }
 modelRetry(reason:string,toolResults:number){this.write('model_retry',{retry_number:1,reason,reused_tool_results:toolResults,reused_search_results:toolResults>0});}
 modelUsage(inputTokens:number|undefined,outputTokens:number|undefined,finishReason?:string){this.write('model_usage',{finish_reason:finishReason,input_tokens:inputTokens,output_tokens:outputTokens});}
 failure(error:ChatError){
  if(this.ended)return;this.ended=true;
  this.write('request_failed',{stage:error.details.stage??this.snapshot().stage,stage_ms:error.details.stageMs??this.snapshot().stage_ms,category:error.details.category??'internal',code:error.details.code??'internal_error',http_status:error.status,upstream_status:error.details.upstreamStatus,timeout_kind:error.details.timeoutKind});
 }
 success(){if(this.ended)return;this.ended=true;this.write('request_complete');}
 publicFailure(error:ChatError){
  return{error:`${error.message} (${stageLabels[error.details.stage??this.snapshot().stage]}, ${Math.round((performance.now()-this.started)/1000)}s; reference ${this.requestId.slice(0,8)})`,
   category:error.details.category??'internal',code:error.details.code??'internal_error',stage:error.details.stage??this.snapshot().stage,elapsedMs:Math.round(performance.now()-this.started),requestId:this.requestId};
 }
 private write(event:string,fields:DiagnosticRecord={}){this.sink({event,request_id:this.requestId,provider:this.provider,elapsed_ms:Math.round(performance.now()-this.started),...this.snapshot(),...fields});}
}

export function chatFailure(error:unknown,{stage='model_wait',signal}: {stage?:ChatStage;signal?:AbortSignal}={}):ChatError{
 if(signal?.aborted)return new ChatError(499,'The connection was closed before the answer finished. Please try again.',{category:'connection',code:'client_disconnected',stage});
 let current=error;let timeout=false,aborted=false,network=false;let kind:NonNullable<ChatError['details']['timeoutKind']>='unknown';
 for(let i=0;i<8&&current&&typeof current==='object';i++){
  if((current as {name?:string}).name==='AI_ToolChoiceViolationError')return new ChatError(502,'The model requested an unavailable tool. Please try again.',{category:'model',code:'model_tool_choice_violation',stage});
  if(current instanceof ChatError){current.details={category:stage==='search'?'search':stage==='request'?'request':'model',code:'request_failed',stage,...current.details};return current;}
  const item=current as {name?:unknown;message?:unknown;code?:unknown;cause?:unknown;lastError?:unknown};
  timeout ||= item.name==='TimeoutError';aborted ||= item.name==='AbortError';
  network ||= ['ECONNRESET','ECONNREFUSED','ENOTFOUND','EPIPE','ETIMEDOUT','UND_ERR_SOCKET'].includes(String(item.code))||(item.name==='TypeError'&&typeof item.message==='string'&&/^(fetch failed|failed to fetch|load failed|terminated|network error)\b/i.test(item.message));
  // Only inspect known SDK timeout labels; never log/return the raw message.
  const match=typeof item.message==='string'?/^(Total|Step|First chunk|Chunk) timeout of \d+ms exceeded$/.exec(item.message):null;
  if(match){timeout=true;kind=({'Total':'total','Step':'step','First chunk':'first_chunk','Chunk':'chunk'} as const)[match[1] as 'Total'|'Step'|'First chunk'|'Chunk'];}
  current=item.lastError??item.cause;
 }
 if(timeout){
  if(kind==='total')return new ChatError(504,'The research request exceeded its total time limit. Please try again.',{category:'request',code:'request_timeout',stage,timeoutKind:kind});
  const search=stage==='search';
  return new ChatError(504,search?'The database search took too long to complete. Please try again.':'The model took too long to respond. Please try again.',{category:search?'search':'model',code:search?'search_timeout':'model_timeout',stage,timeoutKind:search&&kind==='unknown'?'tool':kind});
 }
 if(aborted)return new ChatError(502,'The connection was interrupted before the answer finished. Please try again.',{category:'connection',code:'connection_interrupted',stage});
 if(network&&stage!=='search'&&stage!=='request')return new ChatError(502,'The connection to the model provider was interrupted. Please try again.',{category:'connection',code:'provider_connection_failed',stage});
 if(stage==='request')return new ChatError(503,'The research assistant could not start the request. Please try again.',{category:'internal',code:'internal_error',stage});
 if(stage==='search')return new ChatError(502,'The research database lookup failed. Please try again.',{category:'search',code:'search_failed',stage});
 const code=errorNames(error).reverse().map(name=>sdkCodes.get(name)).find(Boolean);
 if(code)return new ChatError(502,'The model returned an unreadable response. Please try again.',{category:'model',code,stage});
 return new ChatError(502,'The model could not complete the answer. Please try again.',{category:'model',code:'model_failed',stage});
}
