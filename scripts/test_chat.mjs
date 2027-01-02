import assert from 'node:assert/strict';
import { build } from 'esbuild';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { MockLanguageModelV4 } from 'ai/test';
await build({entryPoints:['src/lib/chat-evidence.ts','src/lib/chat-embedding.ts','src/lib/chat-gateway.ts','src/lib/chat-model-request.ts','src/lib/chat-diagnostics.ts','src/lib/chat-provider.ts','src/lib/chat-context.ts','src/lib/chat-origin.ts','src/lib/chat-models.ts','src/lib/chat-tools.ts','src/lib/chat-agent.ts','src/lib/chat-events.ts','src/lib/chat-history.ts','src/app/api/chat/route.ts','src/app/api/chat/models/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outbase:'src',outdir:'.next/chat-tests',outExtension:{'.js':'.mjs'}});
const moduleFor=name=>import(pathToFileURL(path.resolve('.next/chat-tests/'+name+'.mjs')));
const {ChatError,providerHeaders,checkProviderResponse,requestWithRetry}=await moduleFor('lib/chat-provider');
const {bioExcerpt,recentDateRange,chatRepository}=await moduleFor('lib/chat-context');
const {isAllowedChatOrigin}=await moduleFor('lib/chat-origin');
const {listChatModels,representativeModels}=await moduleFor('lib/chat-models');
const {createAgentTools,EvidenceStore,agentToolSchemas}=await moduleFor('lib/chat-tools');
const {runResearchAgent,createAgentModel}=await moduleFor('lib/chat-agent');
const {readSse,ChatConnectionError}=await moduleFor('lib/chat-events');
const {ChatDiagnostics,chatFailure}=await moduleFor('lib/chat-diagnostics');
const {requestModel}=await moduleFor('lib/chat-model-request');
const {chatConversation}=await moduleFor('lib/chat-history');
process.env.COPILOT_AGENT_MODE='integrated';
process.env.COPILOT_SEARCH_MODE='keyword';
const marker='test-key-not-a-real-secret';
assert(isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:3000'}}),true));
assert(!isAllowedChatOrigin(new Request('http://127.0.0.1:3000/api/chat',{headers:{Origin:'http://localhost:4000'}}),true));
assert(!isAllowedChatOrigin(new Request('https://example.com/api/chat',{headers:{Origin:'https://other.example'}}),false));
for(const provider of ['gemini','openai','claude'])assert(!JSON.stringify(providerHeaders(provider,marker)).includes('undefined'));
for(const [status,message,expected] of [[400,'API key not valid',401],[400,'User location is not supported',403],[401,'denied',401],[403,'denied',403],[429,'quota',429],[503,'unavailable',503]]){
 await assert.rejects(()=>checkProviderResponse(Response.json({error:{message}},{status}),'gemini'),e=>e.status===expected&&!e.message.includes(marker));
}
let calls=0;const delays=[];assert.equal((await requestWithRetry('https://example.test',{},async()=>++calls<3?new Response('',{status:503}):Response.json({}),async ms=>{delays.push(ms);})).status,200);assert.equal(calls,3);assert(delays[1]>=2000);
for(const status of [400,401,403,429]){let count=0;await requestWithRetry('https://example.test',{},async()=>{count++;return new Response('',{status});},async()=>{});assert.equal(count,1);}
for(const provider of ['gemini','openai','claude']){
 let page=0;const models=await listChatModels(provider,marker,async(url,options)=>{
  page++;assert(!url.includes(marker));assert.equal(options.headers[provider==='gemini'?'x-goog-api-key':provider==='claude'?'x-api-key':'Authorization'],provider==='openai'?`Bearer ${marker}`:marker);
  if(provider==='gemini')return Response.json(page===1?{models:[{name:'models/gemini-3.8-flash',supportedGenerationMethods:['generateContent']},{name:'models/gemini-image',supportedGenerationMethods:['generateContent']}],nextPageToken:'next'}:{models:[{name:'models/gemini-3.5-flash-lite',supportedGenerationMethods:['generateContent']}]});
  if(provider==='claude')return Response.json({data:[{id:'claude-sonnet-5-5'},{id:'claude-opus-5-5'}],has_more:false});
  return Response.json({data:[{id:'gpt-6.2-sol'},{id:'gpt-6.2-astra'},{id:'gpt-image'}]});
 });assert.equal(models.length,2);assert(representativeModels(provider,models).length<=5);
}
await assert.rejects(()=>listChatModels('openrouter',marker),e=>e.status===400);
console.log('Origins, safe provider errors, bounded retries and representative model discovery passed.');

const excerpt=bioExcerpt('A'.repeat(700)+' reinforcement learning '+'B'.repeat(700),['reinforcement learning']);
assert(excerpt.includes('reinforcement learning')&&excerpt.length<=360);
assert.equal(bioExcerpt(null,[]),null);
const facultyId='11111111-1111-4111-8111-111111111111';
const person={id:facultyId,name:'Example Researcher',university:'Example University',rank:'Professor',bio:'Research on consumer choice and experiments.'};
const paper={id:'journal:one',title:'Language models and consumer choice',abstract:'A randomized field experiment on a platform.',journal:'Journal of Marketing Research',year:2025,publication_date:'2025-05-01',url:'https://doi.org/10.1234/example',doi:'10.1234/example',faculty_ids:[facultyId],keywords:[{id:'kw1',name:'consumer choice'}]};
const searchInput={queries:['language models'],faculty_ids:null,from_date:null,to_date:null,journal:null,offset:0,limit:8};
const {turnRetrieval}=await moduleFor('lib/chat-embedding');
{
 const oldIndex=process.env.COPILOT_SEARCH_INDEX, oldMode=process.env.COPILOT_SEARCH_MODE;
 process.env.COPILOT_SEARCH_INDEX='1';process.env.COPILOT_SEARCH_MODE='rrf';
 let calls=0;
 const rank=turnRetrieval('광고',async q=>{assert.equal(q,'광고');calls++;return Array(1024).fill(0.03125)});
 assert.equal(rank([]),undefined);assert.equal(calls,0);
 const [first,next]=await Promise.all([rank(['ads']),rank(['advertising'])]);
 assert.equal(first.mode,'rrf');assert.equal(first,next);assert.equal(calls,1);
 for(const fail of [async()=>[1],async()=>Array(1024).fill(0),async()=>{throw Error('quota')}])
   assert.equal(await turnRetrieval('ads',fail)(['ads']),undefined);
 process.env.COPILOT_SEARCH_MODE='keyword';
 assert.equal(rank(['ads']),undefined);
 for(const [k,v] of Object.entries({COPILOT_SEARCH_INDEX:oldIndex,COPILOT_SEARCH_MODE:oldMode})){
   if(v===undefined)delete process.env[k];else process.env[k]=v;
 }
}
const repoCalls=[];
const repository={
 searchResearch:async input=>{repoCalls.push(input);return{papers:input.queries.includes('nothing')?[]:[paper],faculty:[person],has_more:false,next_offset:null};},
 searchFaculty:async()=>({faculty:[person],has_more:false,next_offset:null}),
 getResearch:async id=>({papers:id===paper.id?[{...paper,abstract:paper.abstract+' More detail.'}]:[],faculty:[person]}),
 getFaculty:async()=>({faculty:[person]}),getDirectoryStats:async()=>({universities:35,faculty:331,journal_papers:1631}),
};
{
 const {checkPapers,reusableEvidence,normalizeText}=await moduleFor('lib/chat-evidence');
 assert.equal(normalizeText('  Ａnna  Tuchman  '),'Anna Tuchman');
 const rows=[paper,paper,{...paper,id:'b',url:'javascript:alert(1)'},{...paper,id:'c',publication_date:'2023-01-02'},
   {...paper,id:'d',journal:'Econometrica'},{...paper,id:'e',faculty_ids:['unknown']},{...paper,id:'f',title:'  '}];
 const constraints={...searchInput,from_date:'2025-01-01',to_date:'2025-12-31',journal:'Marketing',faculty_ids:[facultyId]};
 const checked=checkPapers({papers:rows,faculty:[person]},constraints);
 assert.equal(checked.papers.length,1);
 assert.deepEqual(checked.excluded,{duplicate:1,invalid_source:2,date:1,journal:1,faculty:1});
 const meta=checkPapers({papers:[{...paper,abstract:null}],faculty:[]});
 assert.equal(meta.papers[0].evidence_level,'metadata');
 assert.deepEqual(meta.papers[0].faculty_ids,[]);
 assert.equal(checkPapers({papers:[],faculty:[]}).evidence_status,'empty');
 assert.equal(checkPapers({papers:[{...paper,url:'https://secret@example.com'}],faculty:[]}).evidence_status,'invalid');
 const profile={toolName:'search_faculty',output:{faculty:[person]}};
 const rejected={toolName:'search_research',output:{error:'invalid_date'}};
 const empty={toolName:'search_research',output:{papers:[]}};
 for(const invalid of [rejected,empty,{toolName:'search_research',output:{papers:[paper]}},{toolName:'search_research',output:{error:'search_timeout'}}]){
   assert.equal(reusableEvidence([profile,invalid]),false);
   assert.equal(reusableEvidence([profile,invalid,{toolName:'search_research',output:checked}]),true);
 }
 assert.equal(reusableEvidence([{toolName:'get_directory_stats',output:{universities:35,faculty:331,journal_papers:0}}]),true);
 const guard=createAgentTools({question:'papers',store:new EvidenceStore(),repository:{
  ...repository,searchResearch:async()=>({papers:rows,faculty:[person]})}});
 assert.equal((await guard.run('search_research',constraints)).papers.length,1);
 assert.equal(guard.store.papers.size,1);
 assert.equal((await guard.run('search_research',{...constraints,from_date:'2026-01-01'})).error,'invalid_date_range');
}
const store=new EvidenceStore();const suite=createAgentTools({question:'최근 3년간 연구',store,repository});
const searched=await suite.run('search_research',searchInput);assert.equal(searched.papers[0].ref,'P1');assert(repoCalls[0].from_date);assert(repoCalls[0].to_date);
await suite.run('search_research',searchInput);assert.equal(repoCalls.length,1);
const detail=await suite.run('get_research',{research_id:'P1'});assert(detail.papers[0].abstract.includes('More detail'));assert.equal(detail.papers[0].ref,'P1');
const duplicate=store.register({papers:[{...paper,id:'faculty:alias',doi:null}],faculty:[person]});assert.equal(duplicate.papers[0].ref,'P1');assert.equal(store.papers.size,1);
const indexedStore=new EvidenceStore();
const distinctWorks=indexedStore.register({papers:[{...paper,id:'oa:W1',doi:null},{...paper,id:'oa:W2',doi:null}]});
assert.deepEqual(distinctWorks.papers.map(p=>p.ref),['P1','P2']);
assert.equal(indexedStore.finalize(paper.title).papers.length,0);
assert.equal(indexedStore.finalize('[P1, P2, P1, P999]').text,'[P1] [P2]');
assert.equal(store.finalize(paper.title).text,paper.title+' [P1]');
assert.equal(store.finalize('Language models').papers.length,0);
assert.equal(store.finalize(paper.title+' [P1]').text,paper.title+' [P1]');
const versions=new EvidenceStore();
versions.register({papers:[{...paper,id:'ssrn:W3',journal:'SSRN',doi:null},{...paper,id:'ssrn:W4',journal:'SSRN',doi:null},{...paper,id:'ssrn:W5',url:'javascript:bad'}]});
assert.equal(versions.finalize(paper.title).papers.length,0);
assert.deepEqual(versions.finalize('[P1,P2,P3]').papers.map(p=>p.ref),['P1','P2']);
assert.equal(versions.finalize('[P3]').text,'');
const final=store.finalize('**Example Researcher** uses experiments [P1] [P999]');assert.deepEqual(final.facultyIds,[facultyId]);assert.equal(final.papers.length,1);assert(!final.text.includes('[P999]'));
assert.equal((await suite.run('search_research',{...searchInput,from_date:'2025-02-31'})).error,'invalid_date');
assert.equal((await suite.run('unknown',{})).error,'unknown_tool');
assert(!agentToolSchemas.search_research.safeParse({...searchInput,limit:1000}).success);
const browse=createAgentTools({question:'Recent work',store:new EvidenceStore(),repository});
await browse.run('search_faculty',{queries:[person.name],university:null,limit:1,offset:0});
for(const [queries,expected] of [[['*'],[]],[[person.name],[]],[[' * ','pricing'],['pricing']]]){
 await browse.run('search_research',{...searchInput,queries,faculty_ids:[facultyId]});
 assert.deepEqual(repoCalls.at(-1).queries,expected);
 assert.deepEqual(repoCalls.at(-1).faculty_ids,[facultyId]);
}
const budget=createAgentTools({question:'counts',store:new EvidenceStore(),repository});for(let i=0;i<5;i++)await budget.run('get_directory_stats',{});assert.equal((await budget.run('get_directory_stats',{})).error,'tool_budget_reached');assert.equal(budget.calls(),5);
const cancelled=new AbortController();cancelled.abort();await assert.rejects(()=>suite.run('get_directory_stats',{},cancelled.signal),e=>e.name==='AbortError');
assert.deepEqual(recentDateRange('최근 3년간','2026-12-12'),{from_date:'2023-12-12',to_date:'2026-12-12'});
assert.deepEqual(recentDateRange('past 1 year','2024-02-29'),{from_date:'2023-02-28',to_date:'2024-02-29'});
assert.deepEqual(chatConversation([{id:'1',role:'user',text:'Failed question'},{id:'2',role:'assistant',status:'error',text:'error'},{id:'3',role:'user',text:'Current question'}]),[{role:'user',content:'Current question'}]);
console.log('Read-only tool validation, date windows, stable citations, alias deduplication, memoization and tool budgets passed.');

const usage={inputTokens:{total:10,noCache:10,cacheRead:0,cacheWrite:0},outputTokens:{total:10,text:10,reasoning:0}};
function modelResult(parts,reason='stop'){
 return{stream:new ReadableStream({start(controller){controller.enqueue({type:'stream-start',warnings:[]});for(const part of parts)controller.enqueue(part);controller.enqueue({type:'finish',finishReason:{unified:reason,raw:reason},usage});controller.close();}})};
}
function toolPart(name,input,id='call-1'){return{type:'tool-call',toolCallId:id,toolName:name,input:JSON.stringify(input)};}
function textParts(text){return[{type:'text-start',id:'answer'},{type:'text-delta',id:'answer',delta:text.slice(0,15)},{type:'text-delta',id:'answer',delta:text.slice(15)},{type:'text-end',id:'answer'}];}
const options=[];let step=0;const events=[];
const model=new MockLanguageModelV4({doStream:async input=>{
 options.push(input);step++;
 if(step===1)return modelResult([toolPart('search_research',{...searchInput,queries:['nothing']}),toolPart('get_directory_stats',{},'stats')],'tool-calls');
 if(step===2){assert(JSON.stringify(input.prompt).includes('"papers":[]'));return modelResult([toolPart('search_research',searchInput,'call-2')],'tool-calls');}
 assert(JSON.stringify(input.prompt).includes('Language models and consumer choice'));
 return modelResult(textParts('**Example Researcher** studies consumer choice using an experiment [P1].'));
}});
const answer=await runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:'Find related work'}],repository,model,emit:event=>events.push(event)});
assert.equal(step,3);assert.equal(options[0].toolChoice.type,'required');assert.equal(options[2].toolChoice.type,'none');assert.equal(answer.papers.length,1);assert.deepEqual(answer.facultyIds,[facultyId]);assert.equal(answer.timing.tools,3);assert(events.filter(e=>e.type==='text').length>=2);assert(!answer.text.startsWith('{'));
let shortSteps=0;
const shortModel=new MockLanguageModelV4({doStream:async()=>++shortSteps===1?modelResult([toolPart('get_directory_stats',{})],'tool-calls'):modelResult(textParts('There are 331 faculty.'))});
const short=await runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:'How many faculty?'}],repository,model:shortModel,emit:()=>{}});assert.equal(shortSteps,2);assert.equal(short.timing.tools,1);
const interrupted=new MockLanguageModelV4({doStream:async()=>modelResult(textParts('unfinished'),'interrupted')});
await assert.rejects(()=>runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:'question'}],repository,model:interrupted,emit:()=>{}}),e=>e.status===502);
console.log('Agent independently batches lookups, retries an empty search and streams a final answer; simple questions stop after one lookup; final step and interruption handling are enforced.');

// The planner may revise an empty search. Only the writer can emit an answer.
for(const revise of [false,true]){
 let plans=0,writes=0;
 const visible=[];
 const planner=new MockLanguageModelV4({doStream:async input=>{
  assert.equal(input.toolChoice.type,'required');
  assert(JSON.stringify(input.prompt).includes('Search Agent'));
  plans++;
  const args=revise&&plans===1?{...searchInput,queries:['nothing']}:searchInput;
  return modelResult([...textParts('planner-only'),toolPart('search_research',args,'lookup-'+plans)],'tool-calls');
 }});
 const writer=new MockLanguageModelV4({doStream:async input=>{
  writes++;
  assert(!input.tools?.length);
  const prompt=JSON.stringify(input.prompt);
  assert(prompt.includes('Answer Agent')&&prompt.includes(paper.title)&&prompt.includes('P1'));
  assert(!prompt.includes('planner-only')&&!prompt.includes('lookup-1'));
  return modelResult(textParts('Consumer choice experiment [P1].'));
 }});
 const result=await runResearchAgent({split:true,model:planner,answerModel:writer,repository,
  connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:'Find papers'}],
  emit:e=>visible.push(e)});
 assert.equal(plans,revise?2:1);assert.equal(writes,1);
 assert.equal(result.papers[0].id,paper.id);
 assert(!JSON.stringify(visible).includes('planner-only'));
}
console.log('Separate search and answer roles, empty lookup recovery and citation transfer passed.');

// Test actual provider adapters against native tool-call SSE fixtures.
function nativeSse(frames){const bytes=new TextEncoder().encode(frames.map(frame=>'data: '+JSON.stringify(frame)+'\n\n').join(''));return new Response(new ReadableStream({start(c){for(let i=0;i<bytes.length;i+=11)c.enqueue(bytes.slice(i,i+11));c.close();}}),{headers:{'Content-Type':'text/event-stream'}});}
// The old Gemini request sent function declarations with NONE, which still produced tool calls.
{
 const connection={provider:'gemini',model:'gemini-test',apiKey:marker};
 let calls=0;
 const adapter=createAgentModel(connection,async(_url,{body})=>{
  calls++;
  const req=JSON.parse(body);
  if(calls===3){
   assert(!req.tools?.length);
   assert(!body.includes('functionResponse')&&!body.includes('functionCall'));
   for(const field of ['previous message','Which papers?','Example Researcher','Language models and consumer choice','P1'])assert(body.includes(field));
   return nativeSse([{candidates:[{content:{role:'model',parts:[{text:'Example Researcher [P1]'}]},finishReason:'STOP'}]}]);
  }
  const fn=calls===1?{name:'search_faculty',args:{queries:['Example'],university:null,offset:0,limit:3}}:{name:'search_research',args:searchInput};
  return nativeSse([{candidates:[{content:{role:'model',parts:[{functionCall:fn,thoughtSignature:'sig'}]},finishReason:'STOP'}]}]);
 });
 const result=await runResearchAgent({connection,model:adapter,repository,conversation:[{role:'user',content:'previous message'},{role:'assistant',content:'Example Researcher'},{role:'user',content:'Which papers?'}],emit:()=>{}});
 assert.equal(calls,3);assert.equal(result.timing.tools,2);assert.equal(result.papers[0].ref,'P1');
 assert.equal(chatFailure({name:'AI_ToolChoiceViolationError'}).details.code,'model_tool_choice_violation');
}
for(const provider of ['gemini','claude','openai']){
 const modelName=provider==='gemini'?'gemini-3.8-flash':provider==='claude'?'claude-sonnet-5-5':'gpt-6.2-sol';
 let requestCount=0;
 const providerModel=createAgentModel({provider,model:modelName,apiKey:marker},async(url,options)=>{
  requestCount++;assert(!String(url).includes(marker));assert(!options.body.includes(marker));const headers=new Headers(options.headers);assert.equal(headers.get(provider==='gemini'?'x-goog-api-key':provider==='claude'?'x-api-key':'authorization'),provider==='openai'?`Bearer ${marker}`:marker);
  const body=JSON.parse(options.body);assert(body.tools.length);assert(!body.response_format);
  if(provider==='gemini')return nativeSse([{candidates:[{content:{role:'model',parts:[{functionCall:{name:'get_directory_stats',args:{}},thoughtSignature:'test-signature'}]},finishReason:'STOP'}],usageMetadata:{promptTokenCount:10,candidatesTokenCount:1,totalTokenCount:11}}]);
  if(provider==='claude')return nativeSse([
   {type:'message_start',message:{id:'msg_test',type:'message',role:'assistant',model:modelName,content:[],stop_reason:null,stop_sequence:null,usage:{input_tokens:10,output_tokens:0}}},
   {type:'content_block_start',index:0,content_block:{type:'tool_use',id:'toolu_test',name:'get_directory_stats',input:{}}},
   {type:'content_block_delta',index:0,delta:{type:'input_json_delta',partial_json:'{}'}},
   {type:'content_block_stop',index:0},{type:'message_delta',delta:{stop_reason:'tool_use',stop_sequence:null},usage:{output_tokens:1}},{type:'message_stop'},
  ]);
  assert.equal(body.store,false);
  const item={type:'function_call',status:'completed',id:'fc_test',call_id:'call_test',name:'get_directory_stats',arguments:'{}'};
  return nativeSse([
   {type:'response.output_item.added',output_index:0,item:{...item,arguments:''}},
   {type:'response.function_call_arguments.delta',item_id:'fc_test',output_index:0,delta:'{}'},
   {type:'response.function_call_arguments.done',item_id:'fc_test',output_index:0,arguments:'{}'},
   {type:'response.output_item.done',output_index:0,item},
   {type:'response.completed',response:{id:'resp_test',created_at:0,model:modelName,status:'completed',output:[item],usage:{input_tokens:10,output_tokens:1,total_tokens:11,input_tokens_details:{cached_tokens:0},output_tokens_details:{reasoning_tokens:0}}}},
  ].map((event,index)=>({...event,sequence_number:index})));
 });
 const streamed=await providerModel.doStream({prompt:[{role:'user',content:[{type:'text',text:'Count faculty'}]}],tools:[{type:'function',name:'get_directory_stats',description:'Read directory counts.',inputSchema:{type:'object',properties:{},additionalProperties:false}}],toolChoice:{type:'required'},providerOptions:provider==='openai'?{openai:{store:false}}:undefined});
 const parts=[];for await(const part of streamed.stream)parts.push(part);
 assert.equal(requestCount,1);assert(!parts.some(p=>p.type==='error'),provider+' adapter rejected fixture');assert(parts.some(p=>p.type==='tool-call'&&p.toolName==='get_directory_stats'));
}
console.log('Gemini, Claude and OpenAI adapters parse native tool calls across split packets; credentials stay in headers and OpenAI storage is disabled.');

const {GET,POST}=await moduleFor('app/api/chat/route');
const savedKey=process.env.GEMINI_API_KEY;delete process.env.GEMINI_API_KEY;
assert.equal((await(await GET()).json()).defaultAvailable,false);
const post=(body,headers={})=>POST(new Request('http://localhost/api/chat',{method:'POST',headers:{Origin:'http://localhost','Content-Type':'application/json',...headers},body:JSON.stringify(body)}));
assert.equal((await post({mode:'default',messages:[{role:'user',content:'hello'}]})).status,503);
assert.equal((await post({}, {Origin:'https://foreign.example'})).status,403);
assert.equal((await post({}, {'Content-Length':'50000'})).status,413);
if(savedKey)process.env.GEMINI_API_KEY=savedKey;
const {POST:modelsPOST}=await moduleFor('app/api/chat/models/route');
assert.equal((await modelsPOST(new Request('http://localhost/api/chat/models',{method:'POST',headers:{Origin:'http://localhost','Content-Type':'application/json'},body:JSON.stringify({provider:'openrouter',apiKey:marker})}))).status,400);
console.log('Chat and model-list routes retain configuration, origin and request-size guards.');

// Diagnostic failures are exercised with mocks, never paid model calls.
{
 const records=[];const trace=new ChatDiagnostics('gemini',record=>records.push(record));
 for(const [label,kind] of [['First chunk','first_chunk'],['Step','step'],['Chunk','chunk']]){
  const failure=chatFailure(new Error('wrapper',{cause:new DOMException(`${label} timeout of 20ms exceeded`,'TimeoutError')}),{stage:'model_stream'});
  assert.equal(failure.details.category,'model');assert.equal(failure.details.timeoutKind,kind);
 }
 assert.equal(chatFailure(new DOMException('Total timeout of 20ms exceeded','TimeoutError')).details.code,'request_timeout');
 const socketError=Object.assign(new Error(marker),{code:'ECONNRESET'});
 assert.equal(chatFailure(socketError,{stage:'model_stream'}).details.category,'connection');
 assert.equal(chatFailure(socketError,{stage:'search'}).details.category,'search');
 const stopped=new AbortController();stopped.abort();
 assert.equal(chatFailure(new Error(marker),{stage:'search',signal:stopped.signal}).details.code,'client_disconnected');
 const broken=createAgentTools({question:marker,store:new EvidenceStore(),diagnostics:trace,repository:{...repository,searchResearch:async()=>{throw new Error('SQL '+marker);}}});
 assert.equal((await broken.run('search_research',searchInput)).error,'search_failed');
 const timeoutRepo={...repository,searchResearch:async()=>{throw new DOMException(marker,'TimeoutError');}};
 const timed=createAgentTools({question:marker,store:new EvidenceStore(),diagnostics:trace,repository:timeoutRepo});
 assert.equal((await timed.run('search_research',searchInput)).error,'search_timeout');
 let attempt=0;await requestWithRetry('https://example.test',{},async()=>++attempt<3?new Response('',{status:503}):Response.json({}),async()=>{},event=>trace.providerAttempt(event));
 let failedSteps=0;
 const failedModel=new MockLanguageModelV4({doStream:async()=>++failedSteps===1?modelResult([toolPart('search_research',searchInput)],'tool-calls'):modelResult(textParts('No matching research exists.'))});
 await assert.rejects(()=>runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:marker}],repository:timeoutRepo,diagnostics:trace,model:failedModel,emit:()=>{}}),e=>e.details?.category==='search'&&e.details?.code==='search_timeout');
 let recoverySteps=0;
 const recoveryRepo={...repository,searchResearch:async()=>{if(recoverySteps===1)throw new Error(marker);return repository.searchResearch(searchInput);}};
 const recoveryModel=new MockLanguageModelV4({doStream:async()=>++recoverySteps<3?modelResult([toolPart('search_research',searchInput,'retry-'+recoverySteps)],'tool-calls'):modelResult(textParts('Related evidence [P1].'))});
 const recovered=await runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:marker}],repository:recoveryRepo,diagnostics:trace,model:recoveryModel,emit:()=>{}});
 assert.equal(recovered.papers.length,1);
 const timeoutModel=new MockLanguageModelV4({doStream:async()=>{throw new DOMException('Step timeout of 65ms exceeded','TimeoutError');}});
 await assert.rejects(()=>runResearchAgent({connection:{provider:'gemini',model:'test',apiKey:marker},conversation:[{role:'user',content:marker}],diagnostics:trace,model:timeoutModel,emit:()=>{}}),e=>e.details?.code==='model_timeout'&&e.details?.timeoutKind==='step');
 const resetBody=new ReadableStream({pull(c){c.error(new Error(marker));}});
 await assert.rejects(async()=>{for await(const _ of readSse(resetBody)){}},e=>e instanceof ChatConnectionError&&!e.message.includes(marker));
 trace.failure(chatFailure(new DOMException('Step timeout of 65ms exceeded','TimeoutError')));
 const summaries=records.filter(r=>r.event==='request_failed');
 assert.equal(summaries.length,1);
 assert.equal(summaries[0].searches.filter(s=>s.outcome==='error').length>=2,true);
 assert(summaries[0].searches.every(s=>Number.isFinite(s.ms)));
 assert.deepEqual(summaries[0].attempts.map(a=>a.http_status),[503,503,200]);
 assert(!JSON.stringify(records).includes(marker));
}
console.log('Diagnostics distinguish model deadlines, failed/timeout database lookups and disconnections; search recovery and sanitized per-tool/retry timing passed.');

{
 const info=console.info,warn=console.warn,request=globalThis.fetch;
 const database=process.env.DATABASE_URL;const records=[];
 console.info=(...args)=>records.push(args);console.warn=(...args)=>records.push(args);
 process.env.DATABASE_URL='postgresql://test.invalid/no-live-access';
 try{
  let attempts=0;globalThis.fetch=async()=>{attempts++;return Response.json({error:{message:marker}},{status:503});};
  const response=await post({mode:'custom',provider:'gemini',model:'gemini-test',apiKey:marker,messages:[{role:'user',content:marker}]});
  assert(response.headers.get('X-Chat-Request-ID'));
  const frames=[];for await(const frame of readSse(response.body))frames.push(JSON.parse(frame));
  const failure=frames.find(f=>f.type==='error');
  assert.equal(attempts,2);assert.equal(failure.category,'model');assert.equal(failure.code,'model_server_error');assert(failure.elapsedMs>=900);assert(failure.error.includes('reference'));
  const logs=records.filter(r=>r[0]==='chat_diagnostic').map(r=>r[1]);
  assert.equal(logs.find(r=>r.event==='request_failed').attempts.length,2);
  assert(logs.some(r=>r.event==='request_failed'&&r.upstream_status===503&&r.stage==='model_wait'));
  globalThis.fetch=async(_url,options)=>new Promise((resolve,reject)=>{if(options.signal?.aborted)reject(options.signal.reason);else options.signal?.addEventListener('abort',()=>reject(options.signal.reason),{once:true});});
  const cancelledResponse=await post({mode:'custom',provider:'gemini',model:'gemini-test',apiKey:marker,messages:[{role:'user',content:marker}]});
  const reader=cancelledResponse.body.getReader();await reader.read();await reader.cancel();
  assert(records.some(r=>r[0]==='chat_diagnostic'&&r[1].code==='client_disconnected'));
  assert(!JSON.stringify(records).includes(marker));
 }finally{
  console.info=info;console.warn=warn;globalThis.fetch=request;
  if(database===undefined)delete process.env.DATABASE_URL;else process.env.DATABASE_URL=database;
 }
}
console.log('SSE route reports correlated provider 503 after bounded retries and logs cancelled requests without prompt/key leakage.');

// Reuse the native model request, not the database/tool step, exactly once.
{
 const logs=[];const trace=new ChatDiagnostics('gemini',record=>logs.push(record));
 const body=JSON.stringify({contents:[{parts:[{functionResponse:{name:'search_research',response:{papers:[{title:'한글 '+marker}]}}}]}],tools:[{functionDeclarations:[{name:'search_research'}]}]});
 const seen=[];let attempt=0;
 const response=await requestModel('https://example.test',{method:'POST',body},async(_url,options)=>{
  seen.push(options.body);attempt++;
  if(attempt===1)return await new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>reject(options.signal.reason),{once:true}));
  return Response.json({ok:true});
 },trace,{headersTimeoutMs:10,wait:async()=>{}});
 assert.equal(response.status,200);assert.equal(attempt,2);assert.deepEqual(seen,[body,body]);
 assert(logs.some(r=>r.event==='model_retry'&&r.reason==='response_headers_timeout'));
 let rejectedAttempts=0;
 await assert.rejects(()=>requestModel('https://example.test',{body},async(_url,options)=>{
  rejectedAttempts++;return new Promise((resolve,reject)=>options.signal.addEventListener('abort',()=>reject(options.signal.reason),{once:true}));
 },trace,{headersTimeoutMs:10}),e=>e.details?.code==='model_timeout'&&e.details?.timeoutKind==='headers');
 assert.equal(rejectedAttempts,2);
 for(const status of [400,401,403,429]){let calls=0;const response=await requestModel('https://example.test',{body},async()=>{calls++;return new Response('',{status});},trace);assert.equal(response.status,status);assert.equal(calls,1);}
 let initialCalls=0;
 const initial=await requestModel('https://example.test',{body},async()=>{initialCalls++;return new Response('',{status:503});},trace,{retryOnce:false});
 assert.equal(initial.status,503);assert.equal(initialCalls,1);
 const aborted=new AbortController();aborted.abort();let cancelledCalls=0;
 await assert.rejects(()=>requestModel('https://example.test',{body,signal:aborted.signal},async()=>{cancelledCalls++;return Response.json({});},trace),e=>e.name==='AbortError');assert.equal(cancelledCalls,0);
 let streamCalls=0;
 const brokenStream=await requestModel('https://example.test',{body},async()=>{streamCalls++;return new Response(new ReadableStream({pull(c){c.error(new TypeError('terminated'));}}));},trace);
 await assert.rejects(()=>brokenStream.text());assert.equal(streamCalls,1);
 assert(!JSON.stringify(logs).includes(marker));
 let providerCalls=0,lookupCalls=0;let failedBody;
 const nativeModel=createAgentModel({provider:'gemini',model:'gemini-test',apiKey:marker},async(_url,options)=>{
  providerCalls++;
  if(providerCalls===1)return nativeSse([{candidates:[{content:{role:'model',parts:[{functionCall:{name:'search_research',args:searchInput},thoughtSignature:'preserved-test-signature'}]},finishReason:'STOP'}],usageMetadata:{promptTokenCount:10,candidatesTokenCount:1,totalTokenCount:11}}]);
  if(providerCalls===2){failedBody=options.body;assert(options.body.includes('functionResponse'));throw new DOMException('temporary request timeout','TimeoutError');}
  assert.equal(options.body,failedBody);assert(options.body.includes('preserved-test-signature'));
  return nativeSse([{candidates:[{content:{role:'model',parts:[{text:'Related research [P1].'}]},finishReason:'STOP'}],usageMetadata:{promptTokenCount:120,candidatesTokenCount:10,totalTokenCount:130}}]);
 },trace);
 const answer=await runResearchAgent({connection:{provider:'gemini',model:'gemini-test',apiKey:marker},conversation:[{role:'user',content:'Find related research'}],model:nativeModel,diagnostics:trace,repository:{...repository,searchResearch:async input=>{lookupCalls++;return repository.searchResearch(input);}},emit:()=>{}});
 assert.equal(providerCalls,3);assert.equal(lookupCalls,1);assert.equal(answer.papers.length,1);
 trace.success();assert(logs.at(-1).usage.some(r=>r.input_tokens===120));
 assert(!JSON.stringify(logs).includes(marker));
}
console.log('Summary logs, exactly one pre-response retry, identical Gemini payload/signature reuse, one database lookup and no retries after streaming/auth/cancellation passed.');

// Use real SDK serialization, with only the network transport replaced.
{
 const {siteGeminiRequest}=await moduleFor('lib/chat-gateway');
 const saved={...process.env};
 const primary='gemini-3.1-flash-lite', second='gemini-3.5-flash-lite', last='gemini-3.8-flash';
 const endpoint='https://generativelanguage.googleapis.com/v1beta/models/'+primary+':streamGenerateContent?alt=sse';
 const connection={provider:'gemini',model:primary,apiKey:marker};
 try{
  delete process.env.GEMINI_CHAT_MODEL;
  delete process.env.CF_ACCOUNT_ID;
  delete process.env.CF_AI_GATEWAY_ID;
  delete process.env.CF_AIG_TOKEN;
  assert.equal((await (await GET()).json()).defaultModel,primary);
  const direct=siteGeminiRequest(primary,async(url,init)=>{
   assert.equal(url,endpoint);assert(!init.headers.has('cf-aig-authorization'));
   return new Response('ok');
  });
  assert.equal(await (await direct(endpoint,{})).text(),'ok');
  process.env.CF_ACCOUNT_ID='a'.repeat(32);
  process.env.CF_AI_GATEWAY_ID='test-gateway';
  assert.throws(()=>siteGeminiRequest(primary,fetch),e=>e.details.code==='gateway_config');
  process.env.CF_AIG_TOKEN='test-gateway-credential';
  const seen=[],records=[];
  const trace=new ChatDiagnostics('gemini',e=>records.push(e));
  const adapter=createAgentModel(connection,async(url,init)=>{
   assert.equal(init.redirect,'manual');
   const h=new Headers(init.headers);
   assert.equal(h.get('cf-aig-authorization'),'Bearer test-gateway-credential');
   assert.equal(h.get('cf-aig-collect-log-payload'),'false');
   assert.equal(h.get('x-goog-api-key'),marker);
   assert.equal(url,endpoint.replace('https://generativelanguage.googleapis.com','https://gateway.ai.cloudflare.com/v1/'+'a'.repeat(32)+'/test-gateway/google-ai-studio').replace(primary,[primary,second,second,last][seen.length]));
   seen.push(init.body);
   if(seen.length===1)return new Response('',{status:429});
   if(seen.length===2)return nativeSse([{candidates:[{content:{role:'model',parts:[{functionCall:{name:'get_directory_stats',args:{}},thoughtSignature:'s'}]},finishReason:'STOP'}]}]);
   if(seen.length===3)return new Response('',{status:503});
   return nativeSse([{candidates:[{content:{role:'model',parts:[{text:'331 faculty'}]},finishReason:'STOP'}]}]);
  },trace,undefined,true);
  const result=await runResearchAgent({connection,model:adapter,conversation:[{role:'user',content:'How many faculty?'}],diagnostics:trace,repository,emit:()=>{}});
  assert.equal(result.text,'331 faculty');assert.equal(result.timing.tools,1);
  assert.equal(seen.length,4);assert.equal(seen[0],seen[1]);assert.equal(seen[2],seen[3]);assert(seen[3].includes('functionResponse'));
  trace.success();
  assert.equal(records.length,1);
  assert.equal(records[0].gateway,true);
  assert.deepEqual(records[0].attempts.map(a=>a.model),[primary,second,second,last]);
  assert.equal(records[0].searches.length,1);
  assert(Number.isFinite(records[0].first_text_ms));
  assert.equal(trace.activeModel,last);assert(!JSON.stringify(records).includes('test-gateway-credential'));
  // Exercise the real Google adapter with HTTP 200 and malformed SSE.
  for(const scenario of ['recover','partial','second_failure','personal','filtered','no_evidence']){
   const originalFetch=globalThis.fetch;
   const traffic=[],events=[],logs=[];
   let searches=0;
   const malformed=()=>new Response('data: {broken\n\n',{headers:{'Content-Type':'text/event-stream'}});
   const frame=(text,finishReason='STOP')=>({candidates:[{content:{role:'model',parts:[{text}]},finishReason}]});
   try{
    globalThis.fetch=async(url,init)=>{
     traffic.push({url:String(url),body:init.body});
     if(scenario==='no_evidence')return malformed();
     if(traffic.length===1)return nativeSse([{candidates:[{content:{role:'model',parts:[{functionCall:{name:'search_research',args:searchInput},thoughtSignature:'signature'}]},finishReason:'STOP'}]}]);
     if(traffic.length===2){
      if(scenario==='partial')return nativeSse([frame('Already sent','MAX_TOKENS')]);
      if(scenario==='filtered')return nativeSse([frame('','SAFETY')]);
      return malformed();
     }
     if(scenario==='second_failure')return new Response('',{status:503});
     return nativeSse([frame('Related research [P1].')]);
    };
    const run=()=>runResearchAgent({split:true,connection,siteDefault:scenario!=='personal',conversation:[{role:'user',content:marker}],
     diagnostics:new ChatDiagnostics('gemini',e=>logs.push(e)),emit:e=>events.push(e),
     repository:{...repository,searchResearch:async input=>{searches++;return repository.searchResearch(input);}}});
    if(scenario==='recover'){
     const answer=await run();
     assert.equal(answer.papers[0].id,paper.id);
     assert.equal(answer.text,'Related research [P1].');
     assert.equal(events.filter(e=>e.type==='text').length,1);
     assert(logs.some(e=>e.event==='sdk_failure'&&e.upstream_status===200&&e.retry_model===second&&e.code==='model_json_parse'));
     assert(logs.some(e=>e.event==='model_retry'&&e.reused_tool_results===1));
    }else await assert.rejects(run);
    const retry=['recover','second_failure'].includes(scenario);
    assert.equal(searches,scenario==='no_evidence'?0:1);
    assert.equal(traffic.length,retry?3:scenario==='no_evidence'?1:2,scenario);
    if(retry){
     assert(traffic[2].url.includes('/models/'+second+':'));
     assert(traffic[2].body.includes(paper.title)&&traffic[2].body.includes('P1'));
     assert(!JSON.parse(traffic[2].body).tools?.length);
    }
    assert(!JSON.stringify(logs).includes(marker));
   }finally{globalThis.fetch=originalFetch;}
  }
  for(const status of [400,401,403,404,429,502,503,504]){
   let count=0;
   const send=siteGeminiRequest(primary,async()=>{count++;return new Response('',{status});});
   assert.equal((await send(endpoint,{})).status,status);assert.equal(count,status===429||status>=500?3:1);
  }
  let attempts=0;
  const timed=siteGeminiRequest(primary,async(url,init)=>{
   if(++attempts===1)return new Promise((_,reject)=>init.signal.addEventListener('abort',()=>reject(init.signal.reason)));
   assert(url.includes(second));return new Response('recovered');
  },undefined,undefined,15);
  assert.equal(await (await timed(endpoint,{})).text(),'recovered');
  const controller=new AbortController();let cancelled=0;
  const stop=siteGeminiRequest(primary,async()=>{cancelled++;controller.abort();throw controller.signal.reason;});
  await assert.rejects(()=>stop(endpoint,{signal:controller.signal}));assert.equal(cancelled,1);
  let streams=0;
  const partial=siteGeminiRequest(primary,async()=>{
   streams++;return new Response(new ReadableStream({start(c){c.enqueue(new Uint8Array([1]));},pull(c){c.error(new Error('interrupted'));}}));
  });
  await assert.rejects(() => partial(endpoint,{}).then(r=>r.text()));assert.equal(streams,1);
  const gatewayBase='https://gateway.ai.cloudflare.com/v1/'+'a'.repeat(32)+'/test-gateway';
  for(const [provider,model,path,auth] of [
   ['gemini',primary,'/google-ai-studio/v1beta/models/'+primary+':streamGenerateContent?alt=sse','x-goog-api-key'],
   ['claude','claude-sonnet-5-5','/anthropic/v1/messages','x-api-key'],
   ['openai','gpt-6.2-sol','/openai/responses','authorization'],
  ]){
   const requests=[],logs=[];
   const personalTrace=new ChatDiagnostics(provider,e=>logs.push(e));
   const custom=createAgentModel({provider,model,apiKey:marker},async(url,init)=>{
    requests.push({url,init});
    return new Response('{}',{status:503});
   },personalTrace);
   await assert.rejects(()=>custom.doStream({prompt:[{role:'user',content:[{type:'text',text:'hello'}]}]}));
   personalTrace.failure(chatFailure(new Error('simulated failure')));
   assert.equal(requests.length,2,provider);
   for(const {url,init} of requests){
    assert.equal(url,gatewayBase+path);
    assert.equal(init.redirect,'manual');
    const h=new Headers(init.headers);
    assert.equal(h.get(auth),provider==='openai'?'Bearer '+marker:marker);
    if(provider!=='openai')assert(!h.has('authorization'));
    assert.equal(h.get('cf-aig-authorization'),'Bearer test-gateway-credential');
    assert.equal(h.get('cf-aig-collect-log-payload'),'false');
    assert.equal(h.get('cf-aig-skip-cache'),'true');
    assert.equal(h.get('cf-aig-max-attempts'),'1');
    assert.equal(init.body,requests[0].init.body);
    if(provider!=='gemini')assert.equal(JSON.parse(init.body).model,model);
   }
   assert.equal(logs.at(-1).gateway,true);
   assert.deepEqual(logs.at(-1).attempts.map(a=>a.model),[model,model]);
   assert(!JSON.stringify(logs).includes(marker));
   await listChatModels(provider,marker,async(url,opts)=>{
    assert(!url.includes('gateway.ai.cloudflare.com'));
    assert(!new Headers(opts.headers).has('cf-aig-authorization'));
    assert.equal(opts.redirect,'manual');
    return Response.json({models:[],data:[]});
   });
  }
 }finally{
  for(const key of ['CF_ACCOUNT_ID','CF_AI_GATEWAY_ID','CF_AIG_TOKEN','GEMINI_CHAT_MODEL']){
   if(saved[key]===undefined)delete process.env[key];else process.env[key]=saved[key];
  }
 }
 console.log('Gateway isolation, fallback order, sticky model, cancellation, deadline and streaming checks passed.');
}

if(process.argv.includes('--live-db')){
 const {default:nextEnv}=await import('@next/env');nextEnv.loadEnvConfig(process.cwd());
 const people=await chatRepository.searchFaculty({queries:['Anna Tuchman'],limit:2});assert(people.faculty.some(f=>f.name==='Anna Tuchman'));
 const research=await chatRepository.searchResearch({queries:['generative AI','large language model'],...recentDateRange('최근 3년간'),limit:8});assert(research.papers.length);assert(research.faculty.length);
 assert(research.papers.every(p=>(p.abstract?.length??0)<=500&&p.keywords.length<=5));
 assert.equal(new Set(research.papers.map(p=>p.title.toLowerCase())).size,research.papers.length);
 const paperDetail=await chatRepository.getResearch(research.papers[0].id);assert.equal(paperDetail.papers.length,1);
 const bio=await chatRepository.getFaculty(people.faculty[0].id);assert.equal(bio.faculty[0].name,'Anna Tuchman');
 const stats=await chatRepository.getDirectoryStats();assert.equal(stats.faculty,331);
 console.log('Live Neon: all five tools return verified records; paper aliases and faculty links remain intact.');
}
