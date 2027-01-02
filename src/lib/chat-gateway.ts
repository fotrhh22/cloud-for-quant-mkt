import { DEFAULT_GEMINI_MODEL } from './chat-defaults';
import { ChatError, type Provider } from './chat-provider';
import { requestModel } from './chat-model-request';
import type { ChatDiagnostics } from './chat-diagnostics';

const order = [DEFAULT_GEMINI_MODEL, 'gemini-3.5-flash-lite', 'gemini-3.8-flash'];
export function geminiRoutes(primary:string) {
  return [primary, ...order.filter(name=>name!==primary)].slice(0,3);
}
const transient = new Set([429, 502, 503, 504]);

function gatewayConfig() {
  const account = process.env.CF_ACCOUNT_ID?.trim();
  const gateway = process.env.CF_AI_GATEWAY_ID?.trim();
  const token = process.env.CF_AIG_TOKEN?.trim();
  if (!gateway && !token && !account) return null;
  if (!account || !/^[a-f0-9]{32}$/i.test(account) || !gateway || !/^[a-z0-9_-]+$/i.test(gateway) || !token || /\s/.test(token)) {
    throw new ChatError(503, 'The AI Gateway configuration is incomplete.', {category:'internal', code:'gateway_config'});
  }
  return {base:'https://gateway.ai.cloudflare.com/v1/'+account+'/'+gateway, token};
}

type Gateway=ReturnType<typeof gatewayConfig>;

function gatewayHeaders(config:Gateway, input:HeadersInit|undefined) {
  const headers=new Headers(input);
  if(config){
    headers.set('cf-aig-authorization','Bearer '+config.token);
    headers.set('cf-aig-collect-log-payload','false');
    headers.set('cf-aig-skip-cache','true');
    headers.set('cf-aig-max-attempts','1');
  }
  return headers;
}

// Restrict personal credentials to the selected inference endpoint. Never rotate
// models or bypass a configured gateway on a failed request.
export function personalModelRequest(provider:Provider, model:string, request:typeof fetch, trace?:ChatDiagnostics, onRetry?:()=>void) {
  const gateway=gatewayConfig();
  if(provider==='gemini'&&!/^[\w.-]+$/.test(model))throw new ChatError(400,'Invalid Gemini model name.');
  const geminiPath='/v1beta/models/'+model+':streamGenerateContent';
  const [origin,path,route]={
    gemini:['https://generativelanguage.googleapis.com',geminiPath,'/google-ai-studio'+geminiPath],
    openai:['https://api.openai.com','/v1/responses','/openai/responses'],
    claude:['https://api.anthropic.com','/v1/messages','/anthropic/v1/messages'],
  }[provider];
  return async (input:RequestInfo|URL, init:RequestInit)=>{
    const url=new URL(input instanceof Request?input.url:input);
    if(url.origin!==origin||url.pathname!==path||init.method!=='POST'){
      throw new ChatError(500,'Unexpected model request.',{category:'internal',code:'gateway_endpoint'});
    }
    const target=(gateway?gateway.base+route:origin+path)+url.search;
    const headers=gatewayHeaders(gateway,init.headers);
    trace?.modelRoute(model,Boolean(gateway));
    return requestModel(target,{...init,headers,redirect:'manual'},request,trace,{onRetry});
  };
}

// Do not commit to an SSE response on headers alone. Once bytes have been
// forwarded to the SDK the stream must never be replayed against another model.
async function firstBytes(response: Response) {
  if (!response.ok || !response.body) return response;
  const reader = response.body.getReader();
  const first = await reader.read();
  if (first.done) throw new TypeError('Empty model stream');
  return new Response(new ReadableStream({
    start(controller) { controller.enqueue(first.value); },
    async pull(controller) {
      const part = await reader.read();
      if (part.done) controller.close();
      else controller.enqueue(part.value);
    },
    cancel(reason) { return reader.cancel(reason); },
  }), {headers:response.headers, status:response.status});
}

// One instance per question. Keep the successful fallback for subsequent tool rounds.
export function siteGeminiRequest(primary:string, request:typeof fetch, trace?:ChatDiagnostics, onFallback?:()=>void, timeoutMs=20000, singleAttempt=false) {
  const gateway = gatewayConfig();
  const models = singleAttempt ? [primary] : geminiRoutes(primary);
  let index = 0;
  return async (input:RequestInfo|URL, init:RequestInit):Promise<Response> => {
    const url = new URL(input instanceof Request ? input.url : input);
    if (url.origin !== 'https://generativelanguage.googleapis.com' || !/^\/v1beta\/models\/[\w.-]+:streamGenerateContent$/.test(url.pathname)) {
      throw new ChatError(500,'Unexpected Gemini request.',{category:'internal',code:'gateway_endpoint'});
    }
    const headers=gatewayHeaders(gateway,init.headers);
    for (;;) {
      init.signal?.throwIfAborted();
      const model = models[index];
      const target = (gateway?gateway.base+'/google-ai-studio':url.origin)+'/v1beta/models/'+model+':streamGenerateContent'+url.search;
      trace?.modelRoute(model,Boolean(gateway));
      const last = index===models.length-1;
      try {
        const response = await requestModel(target,{...init,headers,redirect:'manual'},
          async (u,options)=>firstBytes(await request(u,options)),trace,
          {retryOnce:false,headersTimeoutMs:timeoutMs});
        if (last || !transient.has(response.status)) return response;
        await response.body?.cancel().catch(()=>{});
      } catch (error) {
        if (last || init.signal?.aborted || !(error instanceof ChatError) ||
            !(error.details.code==='model_timeout' || error.details.category==='connection')) throw error;
      }
      init.signal?.throwIfAborted();
      index++;
      onFallback?.();
    }
  };
}
