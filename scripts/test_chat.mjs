import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
await build({entryPoints:['src/lib/chat-provider.ts','src/lib/chat-context.ts','src/lib/chat-origin.ts','src/lib/chat-models.ts','src/app/api/chat/route.ts','src/app/api/chat/models/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outbase:'src',outdir:'.next/chat-tests',outExtension:{'.js':'.mjs'}});
const {generateJson,ChatError,requestWithRetry}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-provider.mjs')));
const {validatePlan,getChatContext}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-context.mjs')));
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
