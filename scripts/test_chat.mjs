import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
await build({entryPoints:['src/lib/chat-provider.ts','src/lib/chat-context.ts','src/lib/chat-origin.ts','src/app/api/chat/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outbase:'src',outdir:'.next/chat-tests',outExtension:{'.js':'.mjs'}});
const {generateJson,ChatError}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-provider.mjs')));
const {validatePlan,getChatContext}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-context.mjs')));
const marker='test-key-not-a-real-secret';
const {isAllowedChatOrigin}=await import(pathToFileURL(path.resolve('.next/chat-tests/lib/chat-origin.mjs')));
assert(isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:3000'}}),true));
assert(isAllowedChatOrigin(new Request('http://localhost:3000/api/chat',{headers:{Origin:'http://127.0.0.1:3000'}}),true));
assert(!isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:4000'}}),true));
assert(!isAllowedChatOrigin(new Request('https://quant-marketing-cloud.fotrhh22.workers.dev/api/chat',{headers:{Origin:'http://localhost:3000'}}),false));
assert(!isAllowedChatOrigin(new Request('http://localhost:3000/api/chat',{headers:{Origin:'null'}}),true));
console.log('Local alias origins pass; foreign origins, mismatched ports and null origins fail.');

for(const provider of ['gemini','openai','openrouter']){
 const value=await generateJson({provider,model:provider==='openrouter'?'google/test-model':'test-model',apiKey:marker},'System instruction',{question:'advertising'},100,async(url,options)=>{
  assert(!url.includes(marker));assert(!options.body.includes(marker));assert(!JSON.parse(options.body).tools);
  assert.equal(provider==='gemini'?options.headers['x-goog-api-key']:options.headers.Authorization,provider==='gemini'?marker:`Bearer ${marker}`);
  const data=provider==='gemini'?{candidates:[{finishReason:'STOP',content:{parts:[{thought:true,text:'not output'},{text:'{"answer":"ok"}'}]}}]}:{choices:[{finish_reason:'stop',message:{content:'{"answer":"ok"}'}}]};
  return Response.json(data);
 });assert.equal(value.answer,'ok');
}
await assert.rejects(()=>generateJson({provider:'gemini',model:'../../evil',apiKey:marker},'',{},100),e=>e instanceof ChatError&&e.status===400);
await assert.rejects(()=>generateJson({provider:'gemini',model:'test',apiKey:marker},'',{},100,async()=>new Response(marker,{status:429})),e=>e.status===429&&!e.message.includes(marker));
for(const [code,message,expected] of [[400,'API key not valid. Please pass a valid API key.',401],[400,'User location is not supported for the API use.',403],[404,'Model not found',400],[503,'High demand',502]]){
 await assert.rejects(()=>generateJson({provider:'gemini',model:'test',apiKey:marker},'',{},100,async()=>Response.json({error:{message}}, {status:code})),e=>e.status===expected&&!e.message.includes(marker));
}
assert.deepEqual(validatePlan({faculty_queries:['Anna Tuchman','Anna Tuchman',13],research_queries:['advertising']}),{faculty_queries:['Anna Tuchman'],research_queries:['advertising']});
console.log('Provider request isolation, secret redaction, quotas, and search validation passed.');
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
