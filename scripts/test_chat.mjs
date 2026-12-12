import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
await build({entryPoints:['src/lib/chat-provider.ts','src/lib/chat-context.ts','src/lib/chat-origin.ts','src/lib/chat-models.ts','src/lib/chat-stream.ts','src/lib/chat-events.ts','src/lib/chat-schema.ts','src/lib/chat-history.ts','src/app/api/chat/route.ts','src/app/api/chat/models/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outbase:'src',outdir:'.next/chat-tests',outExtension:{'.js':'.mjs'}});
const {generateJson,ChatError,requestWithRetry}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-provider.mjs')));
const {validatePlan,getChatContext,compactChatContext,recentDateRange}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-context.mjs')));
const marker='test-key-not-a-real-secret';
const {isAllowedChatOrigin}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-origin.mjs')));
assert(isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:3000'}}),true));
assert(isAllowedChatOrigin(new Request('http://localhost:3000/api/chat',{headers:{Origin:'http://127.0.0.1:3000'}}),true));
assert(!isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:4000'}}),true));
assert(!isAllowedChatOrigin(new Request('https://quant-marketing-cloud.fotrhh22.workers.dev/api/chat',{headers:{Origin:'http://localhost:3000'}}),false));
assert(!isAllowedChatOrigin(new Request('http://localhost:3000/api/chat',{headers:{Origin:'null'}}),true));
console.log('Local alias origins pass; foreign origins, mismatched ports and null origins fail.');

for(const provider of ['gemini','openai','claude']){
 const value=await generateJson({provider,model:'test-model',apiKey:marker},'System instruction',{question:'advertising'},100,async(url,options)=>{
  assert(!url.includes(marker));assert(!options.body.includes(marker));assert(!JSON.parse(options.body).tools);
  assert.equal(provider==='gemini'?options.headers['x-goog-api-key']:options.headers.Authorization,provider==='gemini'?marker:`Bearer ${marker}`);
  const data=provider==='gemini'?{candidates:[{finishReason:'STOP',content:{parts:[{thought:true,text:'not output'},{text:'{"answer":"ok"}'}]}}]}:provider==='claude'?{stop_reason:'end_turn',content:[{type:'text',text:'{"answer":"ok"}'}]}:{status:'completed',output:[{type:'message',content:[{type:'output_text',text:'{"answer":"ok"}'}]}]};
  if(provider==='claude'){assert.equal(options.headers['anthropic-version'],'2026-10-21');assert(url.includes('api.anthropic.com/v1/messages'));assert.equal(JSON.parse(options.body).system,'System instruction');}
  if(provider==='openai'){assert(url.endsWith('/v1/responses'));assert.equal(JSON.parse(options.body).store,false);}
  return Response.json(data);
 });assert.equal(value.answer,'ok');
}
await assert.rejects(()=>generateJson({provider:'gemini',model:'../../evil',apiKey:marker},'',{},100),e=>e instanceof ChatError&&e.status===400);
await assert.rejects(()=>generateJson({provider:'gemini',model:'test',apiKey:marker},'',{},100,async()=>new Response(marker,{status:429})),e=>e.status===429&&!e.message.includes(marker));
for(const [code,message,expected] of [[400,'API key not valid. Please pass a valid API key.',401],[400,'User location is not supported for the API use.',403],[404,'Model not found',400],[503,'High demand',503]]){
 await assert.rejects(()=>generateJson({provider:'gemini',model:'test',apiKey:marker},'',{},100,async()=>Response.json({error:{message}}, {status:code})),e=>e.status===expected&&!e.message.includes(marker));
}
for(const [status,message,expected,fragment] of [
 [401,'invalid x-api-key',401,'authenticate'],
 [403,'permission denied',403,'denied access'],
 [400,'This API key must include a workspace',403,'workspace'],
 [400,'Your credit balance is too low',402,'credits'],
]){
 await assert.rejects(()=>generateJson({provider:'claude',model:'claude-test',apiKey:marker},'',{},100,async()=>Response.json({error:{message}},{status})),e=>e.status===expected&&e.message.includes(fragment)&&!e.message.includes(marker));
}
let retryCalls=0;const delays=[];
const recovered=await requestWithRetry('https://example.test',{signal:AbortSignal.timeout(5000)},async()=>++retryCalls<3?new Response('',{status:503}):Response.json({ok:true}),async ms=>{delays.push(ms);});
assert.equal(recovered.status,200);assert.equal(retryCalls,3);assert(delays[0]>=1000&&delays[1]>=2000);
for(const status of [400,401,403,429]){
 let count=0;await requestWithRetry('https://example.test',{},async()=>{count++;return new Response('',{status});},async()=>{});assert.equal(count,1);
}
let exhausted=0;const unavailable=await requestWithRetry('https://example.test',{},async()=>{exhausted++;return new Response('',{status:503});},async()=>{});
assert.equal(unavailable.status,503);assert.equal(exhausted,3);
console.log('Transient server failures recover within two retries; authentication and quota errors are never retried.');
assert.deepEqual(validatePlan({faculty_queries:['Anna Tuchman','Anna Tuchman',13],research_queries:['advertising']}),{faculty_queries:['Anna Tuchman'],research_queries:['advertising']});
console.log('Provider request isolation, secret redaction, quotas, and search validation passed.');
const {listChatModels,representativeModels}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-models.mjs')));
for(const provider of ['gemini','openai','claude']){
 let calls=0;
 const models=await listChatModels(provider,marker,async(url,options)=>{
  assert(!url.includes(marker));assert.equal(provider==='gemini'?options.headers['x-goog-api-key']:options.headers.Authorization,provider==='gemini'?marker:`Bearer ${marker}`);calls++;
  if(provider==='gemini')return Response.json(calls===1?{models:[{name:'models/gemini-test',displayName:'Gemini Test',supportedGenerationMethods:['generateContent']},{name:'models/gemini-test-image',supportedGenerationMethods:['generateContent']},{name:'models/gemini-embedding',supportedGenerationMethods:['embedContent']}],nextPageToken:'second'}:{models:[{name:'models/gemini-new',supportedGenerationMethods:['generateContent']}]});
  if(provider==='claude')return Response.json(calls===1?{data:[{id:'claude-test',display_name:'Claude Test'}],has_more:true,last_id:'claude-test'}:{data:[{id:'claude-test-2',display_name:'Claude Test 2'}],has_more:false});
  return Response.json({data:[{id:'gpt-test'},{id:'gpt-image-test'},{id:'text-embedding-test'},{id:'o3'},{id:'gpt-realtime'}]});
 });
 assert.equal(models.length,2);assert(!JSON.stringify(models).includes(marker));assert.equal(calls,provider==='openai'?1:2);
}
const curated=representativeModels('claude',[
 {id:'claude-3-5-haiku-20241022',name:'Haiku 3.5'},
 {id:'claude-haiku-4-5',name:'Haiku 4.5'},
 {id:'claude-sonnet-4-5',name:'Sonnet 4.5'},
 {id:'claude-sonnet-4-6',name:'Sonnet 4.6'},
 {id:'claude-opus-4-6',name:'Opus 4.6'}]);
assert.deepEqual(curated.map(m=>m.name),['Haiku','Sonnet','Opus']);
assert.equal(curated[0].id,'claude-haiku-4-5');assert.equal(curated[1].id,'claude-sonnet-4-6');
const geminiCurated=representativeModels('gemini',[
 {id:'gemini-2.5-flash',name:'Gemini Flash'}, {id:'gemini-3.8-flash',name:'Gemini Flash'},
 {id:'gemini-3.8-flash-lite',name:'Gemini Flash Lite'}, {id:'gemini-3.8-pro',name:'Gemini Pro'}]);
assert.deepEqual(geminiCurated.map(m=>m.name),['Flash','Flash Lite','Pro']);
assert.equal(geminiCurated[0].id,'gemini-3.8-flash');
assert.deepEqual(representativeModels('openai',[{id:'gpt-6.1-sol',name:'GPT Sol'},{id:'gpt-6.2-sol',name:'GPT Sol'},{id:'gpt-6.2-astra',name:'GPT Astra'},{id:'gpt-image',name:'Image'}]).map(m=>m.name),['Sol','Astra']);
assert.deepEqual(representativeModels('openai',[{id:'gpt-other',name:'Other'}]),[]);
console.log('Family picker keeps simple labels, resolves latest IDs, and never substitutes an unrelated family.');
await assert.rejects(()=>listChatModels('openrouter',marker,async()=>{throw new Error('must not contact removed provider');}),e=>e.status===400);
await assert.rejects(()=>listChatModels('claude',marker,async()=>Response.json({error:{message:marker}},{status:401})),e=>e.status===401&&!e.message.includes(marker));
console.log('Dynamic model discovery, pagination, text-only filtering and removed-provider rejection passed.');

const {GET,POST}=await import(pathToFileURL(path.resolve('.next/chat-tests/app/api/chat/route.mjs')));
const savedGemini=process.env.GEMINI_API_KEY;
delete process.env.GEMINI_API_KEY;
assert.equal((await (await GET()).json()).defaultAvailable,false);
const post=(body,headers={})=>POST(new Request('http://localhost/api/chat',{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(body)}));
assert.equal((await post({mode:'default',messages:[{role:'user',content:'hello'}]})).status,503);
assert.equal((await post({mode:'custom',provider:'gemini',messages:[{role:'user',content:'hello'}]})).status,400);
assert.equal((await post({}, {Origin:'https://other.example'})).status,403);
assert.equal((await post({}, {'Content-Length':'50000'})).status,413);
if(savedGemini)process.env.GEMINI_API_KEY=savedGemini;
console.log('Chat API configuration, key requirement, same-origin and payload guards passed.');
const {POST:modelsPOST}=await import(pathToFileURL(path.resolve('.next/chat-tests/app/api/chat/models/route.mjs')));
const modelPost=(body,headers={})=>modelsPOST(new Request('http://localhost/api/chat/models',{method:'POST',headers:{'Content-Type':'application/json',...headers},body:JSON.stringify(body)}));
assert.equal((await modelPost({provider:'openrouter',apiKey:marker})).status,400);
assert.equal((await modelPost({provider:'claude',apiKey:''})).status,400);
assert.equal((await modelPost({}, {Origin:'https://other.example'})).status,403);
console.log('Model-list endpoint validates provider, credentials and origin before calling upstream.');


if(process.argv.includes('--live-db')){
 const {default:nextEnv}=await import('@next/env');nextEnv.loadEnvConfig(process.cwd());
 const context=await getChatContext({faculty_queries:['Anna Tuchman'],research_queries:[]});
 assert(context.faculty.some(f=>f.name==='Anna Tuchman'));assert(context.papers.length>0);assert(context.stats.faculty===331);
 assert(context.papers.some(p=>p.faculty_ids.includes(context.faculty.find(f=>f.name==='Anna Tuchman').id)));
 for(const person of context.faculty)assert(!('assets' in person));
 console.log('Live Neon retrieval passed:',context.faculty.length,'faculty;',context.papers.length,'deduplicated papers.');
 const topic=await getChatContext({faculty_queries:[],research_queries:['advertising']});assert(topic.papers.length>0);assert(topic.faculty.length>0);
 console.log('Global topic retrieval passed:',topic.faculty.length,'faculty;',topic.papers.length,'papers.');
}

// Provider streams must surface readable answer text before final JSON metadata.
const {streamAnswer}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-stream.mjs')));
const {readSse,partialAnswer}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-events.mjs')));
const answer='**광고 효과**\nA quote: "test" and a slash \\ [P1]';
const payload=JSON.stringify({answer,faculty_ids:['known-id'],paper_ids:['P1']});
for(let n=0;n<=payload.length;n++){
 const partial=partialAnswer(payload.slice(0,n));assert(answer.startsWith(partial));
}
assert.equal(partialAnswer(payload),answer);
function sse(frames){
 const bytes=new TextEncoder().encode(frames.map(frame=>'data: '+JSON.stringify(frame)+'\r\n\r\n').join(''));
 return new Response(new ReadableStream({start(controller){for(let i=0;i<bytes.length;i+=7)controller.enqueue(bytes.slice(i,i+7));controller.close();}}),{headers:{'Content-Type':'text/event-stream'}});
}
for(const provider of ['gemini','openai','claude']){
 const chunks=[payload.slice(0,30),payload.slice(30,55),payload.slice(55)];let frameCount=0;const seen=[];
 const result=await streamAnswer({provider,model:'test-model',apiKey:marker},'System',{},text=>seen.push(text),undefined,async(url,options)=>{
  frameCount++;assert(!url.includes(marker));assert(!options.body.includes(marker));
  const body=JSON.parse(options.body);
  let frames;
  if(provider==='gemini'){
   assert(url.includes(':streamGenerateContent?alt=sse'));assert.equal(body.generationConfig.responseMimeType,'application/json');assert(body.generationConfig.responseJsonSchema.required.includes('answer'));
   frames=chunks.map((text,i)=>({candidates:[{content:{parts:[{thought:true,text:'private reasoning'},{text}]},...(i===chunks.length-1?{finishReason:'STOP'}:{})}]}));
  }else if(provider==='claude'){
   assert.equal(body.stream,true);assert.equal(body.output_config.format.type,'json_schema');assert.equal(body.output_config.format.schema.additionalProperties,false);frames=[...chunks.map(text=>({type:'content_block_delta',delta:{type:'text_delta',text}})),{type:'message_delta',delta:{stop_reason:'end_turn'}},{type:'message_stop'}];
  }else{
   assert.equal(body.stream,true);assert.equal(body.store,false);assert.equal(body.text.format.type,'json_schema');frames=[...chunks.map(delta=>({type:'response.output_text.delta',delta})),{type:'response.completed',response:{status:'completed'}}];
  }
  return sse(frames);
 });
 assert.equal(result.answer,answer);assert.equal(frameCount,1);assert.equal(seen.at(-1),answer);assert(seen.length>1);assert(seen.every(text=>!text.includes('private reasoning')));
}
await assert.rejects(()=>streamAnswer({provider:'gemini',model:'test',apiKey:marker},'',{},()=>{},undefined,async()=>sse([{candidates:[{content:{parts:[{text:payload}]}}]}])),e=>e.status===502);
await assert.rejects(()=>streamAnswer({provider:'openai',model:'test',apiKey:marker},'',{},()=>{},undefined,async()=>sse([{type:'error',error:{message:marker}}])),e=>!e.message.includes(marker));
const compactInput={faculty:[{id:'f',name:'Example',university:'U',rank:'Professor',bio:'b'.repeat(5000)}],papers:Array.from({length:18},(_,i)=>({id:String(i),title:'Paper',abstract:'a'.repeat(8000),journal:'J',year:2025,url:'https://example.edu',faculty_ids:['f'],keywords:Array.from({length:20},(_,i)=>({id:String(i),name:'keyword'}))})),stats:{faculty:331},scope:'stored'};
const research=compactChatContext({faculty_queries:[],research_queries:['advertising'],kind:'research'},compactInput);
assert.equal(research.papers.length,8);assert(research.papers.reduce((sum,p)=>sum+(p.abstract?.length??0),0)<=22000);assert.equal(research.papers[0].keywords.length,8);assert(research.papers[0].abstract_truncated);
assert.equal(compactChatContext({faculty_queries:['Example'],research_queries:[],kind:'bio'},compactInput).papers.length,0);
assert.equal(compactInput.papers[0].abstract.length,8000);
console.log('Streaming works for all three providers across split UTF-8 packets; incomplete streams fail safely; context budgets preserve source data.');

// Exercise the real route without network or Neon: model discovery is skipped
// when the browser already resolved a model, and sources remain allow-listed.
const {readFile}=await import('node:fs/promises');
await build({entryPoints:['src/app/api/chat/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outfile:'.next/chat-tests/route-stream-mock.mjs',plugins:[{name:'mock-neon-context',setup(build){
 build.onLoad({filter:/\/chat-context\.ts$/},async args=>{
  const source=await readFile(args.path,'utf8');const start=source.indexOf('export async function getChatContext(');const end=source.indexOf('// Bound only',start);
  return{contents:source.slice(0,start)+'export async function getChatContext(){return globalThis.__chatTestContext;}\n'+source.slice(end),loader:'ts',resolveDir:path.dirname(args.path)};
 });
}}]});
const {POST:streamPOST}=await import(pathToFileURL(path.resolve('.next/chat-tests/route-stream-mock.mjs')));
const originalFetch=globalThis.fetch;const originalDatabase=process.env.DATABASE_URL;
let releasePlan;const plannerGate=new Promise(resolve=>{releasePlan=resolve;});let requests=0;
globalThis.__chatTestContext=compactInput;process.env.DATABASE_URL='test-only-no-network';
try{
 globalThis.fetch=async(url,options)=>{
  requests++;assert(!url.includes('/models'));assert.equal(options.method,'POST');const body=JSON.parse(options.body);
  if(!body.stream){await plannerGate;return Response.json({status:'completed',output:[{content:[{type:'output_text',text:JSON.stringify({faculty_queries:[],research_queries:['advertising'],kind:'recommendations'})}]}]});}
  const text=JSON.stringify({answer:'**Related research** [P1]',faculty_ids:['f','unknown-person'],paper_ids:['P1','P99']});
  return sse([{type:'response.output_text.delta',delta:text.slice(0,30)},{type:'response.output_text.delta',delta:text.slice(30)},{type:'response.completed',response:{status:'completed'}}]);
 };
 const response=await streamPOST(new Request('http://localhost/api/chat',{method:'POST',headers:{Origin:'http://localhost','Content-Type':'application/json'},body:JSON.stringify({mode:'custom',provider:'openai',model:'gpt-test',apiKey:marker,messages:[{role:'user',content:'Advertising professors'}]})}));
 assert.equal(response.headers.get('Content-Type'),'text/event-stream; charset=utf-8');
 const reader=response.body.getReader();const first=await reader.read();assert(new TextDecoder().decode(first.value).includes('Understanding your question'));reader.releaseLock();releasePlan();
 const events=[];for await(const frame of readSse(response.body))events.push(JSON.parse(frame));
 const done=events.find(e=>e.type==='done');assert(done);assert(events.some(e=>e.type==='text'));assert.equal(events.filter(e=>e.type==='text').map(e=>e.delta).join(''),done.text);assert.deepEqual(done.facultyIds,['f']);assert.equal(done.papers.length,1);assert.equal(done.papers[0].ref,'P1');assert.equal(requests,2);
 console.log('Route streams status before the planner completes, performs exactly two model POSTs and no discovery GET, and filters unknown source IDs.');
}finally{releasePlan();globalThis.fetch=originalFetch;delete globalThis.__chatTestContext;if(originalDatabase===undefined)delete process.env.DATABASE_URL;else process.env.DATABASE_URL=originalDatabase;}

const {PLAN_SCHEMA}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-schema.mjs')));
for(const provider of ['claude','openai','gemini']){
 await generateJson({provider,model:'test',apiKey:marker},'Plan',{},900,async(url,options)=>{
  const body=JSON.parse(options.body);
  if(provider==='claude')assert.deepEqual(body.output_config.format.schema,PLAN_SCHEMA);
  if(provider==='openai')assert.deepEqual(body.text.format.schema,PLAN_SCHEMA);
  if(provider==='gemini')assert.deepEqual(body.generationConfig.responseJsonSchema,PLAN_SCHEMA);
  const json=JSON.stringify({faculty_queries:[],research_queries:['generative AI'],related_queries:['consumer decision'],kind:'recommendations',from_date:null,to_date:null});
  return Response.json(provider==='claude'?{stop_reason:'end_turn',content:[{type:'text',text:json}]}:provider==='gemini'?{candidates:[{finishReason:'STOP',content:{parts:[{text:json}]}}]}:{status:'completed',output:[{content:[{type:'output_text',text:json}]}]});
 },undefined,PLAN_SCHEMA);
}
assert.deepEqual(recentDateRange('최근 3년간 생성형 AI','2026-12-12'),{from_date:'2023-12-12',to_date:'2026-12-12'});
assert.deepEqual(recentDateRange('past 1 year','2024-02-29'),{from_date:'2023-02-28',to_date:'2024-02-29'});
assert.deepEqual(recentDateRange('최근 0년간','2026-12-12'),{});
assert.deepEqual(validatePlan({from_date:'2026-02-31',to_date:'bad'}),{faculty_queries:[],research_queries:[]});
const {chatConversation}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-history.mjs')));
assert.deepEqual(chatConversation([{id:'one',role:'user',text:'Old failed question'},{id:'two',role:'assistant',status:'error',text:'Unreadable response'},{id:'three',role:'user',text:'New question'}]),[{role:'user',content:'New question'}]);
assert.deepEqual(chatConversation([{id:'one',role:'user',text:'Previous'},{id:'two',role:'assistant',status:'streaming',text:'Unfinished'},{id:'err',role:'assistant',status:'error',text:'Error'},{id:'three',role:'user',text:'Current'}]),[{role:'user',content:'Current'}]);
console.log('All providers receive structured output schemas; recent-date windows are enforced; failed/partial answers do not contaminate later conversations.');
