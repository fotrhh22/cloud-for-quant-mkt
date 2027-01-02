import {checkPapers,normalizeText,validFaculty} from './chat-evidence';
import { turnRetrieval } from './chat-embedding';
import { tool } from 'ai';
import { z } from 'zod';
import { chatFailure, type ChatDiagnostics } from './chat-diagnostics';
import type { ChatError } from './chat-provider';
import { chatRepository, recentDateRange, todayKst, validDate, type ChatRepository, type ContextFaculty, type ContextPaper } from './chat-context';

export const MAX_LOOKUPS=5;
const queryList=z.array(z.string().min(1).max(120)).max(6);
const date=z.string().trim().nullable().describe('ISO YYYY-MM-DD for explicit time constraints. Null for unspecified bounds, including vague recency.');
const page={offset:z.number().int().min(0).max(200).describe('Use 0 first; use next_offset to request another page.'),limit:z.number().int().min(1).max(12).describe('Results per page, normally 4–6; maximum 12.')};
export const agentToolSchemas={
 search_research:z.object({queries:queryList.describe('One short English subject phrase, optionally one or two focused alternatives. OR across phrases, AND across words in a phrase. Omit filler like impact or study. For a professor’s recent work, use faculty_ids and queries: [] without a name or wildcard.'),faculty_ids:z.array(z.string().uuid()).max(12).nullable().describe('Only IDs returned by faculty tools, or null for all faculty.'),from_date:date,to_date:date,journal:z.string().max(180).nullable().describe('Use the full journal name when explicitly requested. Use SSRN for SSRN posts. Null includes all sources.'),...page,limit:page.limit.describe('Retrieve 10 paper candidates for discovery, maximum 12.')}),
 search_faculty:z.object({queries:queryList.describe('Alternative names, university names or short English Bio phrases; empty array browses the roster.'),university:z.string().max(180).nullable().describe('University or business school name substring, or null.'),...page}),
 get_research:z.object({research_id:z.string().min(1).max(500).describe('A paper ID, DOI, OpenAlex ID, or P-reference returned by a tool in this turn. For a previous turn, find the title again first.')}),
 get_faculty:z.object({faculty_id:z.string().uuid().describe('Exact faculty ID returned by a search or paper result.')}),
 get_directory_stats:z.object({}),
};
export const toolDescriptions={
 search_research:'Search faculty publications, the six-journal collection and SSRN posts by title, abstract and OpenAlex keywords. Start here for subject-based recommendations. The original question guides semantic search when available. Keep lexical queries short. Results are candidates with potentially truncated abstracts, P references and linked directory faculty, not a complete author list. For a named professor use their faculty ID, with empty queries for all topics.',
 search_faculty:'Resolve names and affiliations, or find English Bio matches. This does not search papers. For a comparison search each person separately. Use returned IDs in search_research for publication claims. Empty Bio matches do not rule out topic expertise.',
 get_research:'Retrieve one longer stored abstract by current paper reference or ID when a short snippet is insufficient and a lookup is available. This does not access full text or external websites. Never invent IDs.',
 get_faculty:'Read one directory biography and affiliation for career, education or research interests. Use actual publication links for authorship or specific results.',
 get_directory_stats:'Return university, faculty six-journal article and SSRN post totals. Do not infer totals from a search page or confuse journal counts with all faculty research.',
};
export type ToolName=keyof typeof agentToolSchemas;
export class EvidenceStore{
 faculty=new Map<string,ContextFaculty>();papers=new Map<string,ContextPaper&{ref:string}>();private aliases=new Map<string,string>();private identities=new Map<string,string>();
 register<T extends {faculty?:ContextFaculty[];papers?:ContextPaper[]}>(result:T){
  for(const person of result.faculty??[]){const old=this.faculty.get(person.id);this.faculty.set(person.id,{...person,bio:(person.bio?.length??0)>=(old?.bio?.length??0)?person.bio:old?.bio??null});}
  const papers=(result.papers??[]).map(paper=>{
   // The indexed catalog already resolved conflicts between identically titled papers.
   const identity=/^(doi|oa|title|ssrn):/.test(paper.id)?paper.id:(paper.title+'|'+paper.journal).normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}|]/gu,'');
   const ref=this.identities.get(identity)??`P${this.papers.size+1}`;const old=this.papers.get(ref);
   const saved={...paper,ref,faculty_ids:[...new Set([...(old?.faculty_ids??[]),...paper.faculty_ids])],abstract:(paper.abstract?.length??0)>=(old?.abstract?.length??0)?paper.abstract:old?.abstract??null};
   this.papers.set(ref,saved);this.identities.set(identity,ref);this.aliases.set(paper.id,ref);if(paper.doi)this.aliases.set(paper.doi,ref);
   return{...paper,ref,faculty_ids:saved.faculty_ids};
  });
  return{...result,...(result.papers?{papers}:{})};
 }
 resolvePaper(id:string){return this.papers.get(this.aliases.get(id)??id)?.id??id;}
 finalize(text:string){
  const eligible=new Map([...this.papers].filter(([,p])=>{
   try{const u=new URL(p.url);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password;}catch{return false;}
  }));
  const group=/\[(P\d+(?:\s*,\s*P\d+)*)\]/g;
  text=text.slice(0,18000).replace(group,(_,list:string)=>
   [...new Set(list.split(/\s*,\s*/))].filter(ref=>eligible.has(ref)).map(ref=>'['+ref+']').join(' '));
  const refs=(body:string)=>new Set(Array.from(body.matchAll(/\[(P\d+)\]/g),m=>m[1]));
  const explicit=refs(text);
  // Recover only a unique full title. Never guess from fragments or duplicate editions.
  const titles=new Map<string,string|null>();
  for(const {title,ref} of this.papers.values()){
   const key=title.trim().toLowerCase();
   if(key)titles.set(key,titles.has(key)?null:ref);
  }
  const escaped=[...titles.keys()].sort((a,b)=>b.length-a.length).map(t=>t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&'));
  if(escaped.length){
   const pattern=new RegExp('(?<![\\p{L}\\p{N}])(?:'+escaped.join('|')+')(?![\\p{L}\\p{N}])','giu');
   text=text.replace(pattern,(title:string,at:number)=>{
    const ref=titles.get(title.toLowerCase());
    if(!ref||!eligible.has(ref)||explicit.has(ref))return title;
    const rest=text.slice(at+title.length);
    if(/^\]\(|^[*_"”’'\s]*(?:\(\d{4}\)\s*)?\[P\d+\]/.test(rest))return title;
    explicit.add(ref);
    return title+' ['+ref+']';
   }).slice(0,18000);
  }
  const cited=refs(text);
  const selected=[...eligible.values()].filter(p=>cited.has(p.ref));
  const facultyIds=new Set(selected.flatMap(p=>p.faculty_ids));
  for(const f of this.faculty.values())if(text.toLowerCase().includes(f.name.toLowerCase()))facultyIds.add(f.id);
  return{text,facultyIds:[...facultyIds].filter(id=>this.faculty.has(id)),papers:selected.map(p=>({id:p.id,ref:p.ref,title:p.title,url:p.url}))};
 }
}
export function createAgentTools({question,embed,store,signal,repository=chatRepository,onTool=()=>{},diagnostics}:{question:string;embed?:(q:string)=>Promise<unknown>;store:EvidenceStore;signal?:AbortSignal;repository?:ChatRepository;onTool?:(name:ToolName)=>void;diagnostics?:ChatDiagnostics}){
 let calls=0;let outputChars=0;let successes=0;const failures:ChatError[]=[];
 const retrieval=turnRetrieval(question,embed);
 const window=recentDateRange(question);const memo=new Map<string,unknown>();
 async function execute(name:ToolName,input:Record<string,unknown>,toolSignal?:AbortSignal){
  const activeSignal=signal&&toolSignal?AbortSignal.any([signal,toolSignal]):signal??toolSignal;
  const remember=<T extends {faculty?:ContextFaculty[];papers?:ContextPaper[]}>(result:T)=>{activeSignal?.throwIfAborted();return store.register(result);};
  activeSignal?.throwIfAborted();if(!Object.hasOwn(toolDescriptions,name))return{error:'unknown_tool'};if(calls>=MAX_LOOKUPS)return{error:'tool_budget_reached',guidance:'Use the evidence already returned and state any remaining uncertainty.'};calls++;onTool(name);
  if(outputChars>=80000)return{error:'evidence_budget_reached',guidance:'Answer from the evidence already retrieved.'};
  const key=name+JSON.stringify(input);if(memo.has(key))return memo.get(key);
  let result;
   if(name==='search_research'){
    const a=agentToolSchemas.search_research.parse(input);
    // A wildcard is not a lexeme in PostgreSQL full-text search. Preserve real
    // topic terms and use the existing empty-list browse mode for wildcard-only calls.
    a.journal=a.journal?normalizeText(a.journal)||null:null;
    a.queries=a.queries.map(normalizeText).filter(q=>q&&q!=='*'&&!a.faculty_ids?.some(id=>store.faculty.get(id)?.name.toLowerCase()===q.toLowerCase()));
    if((a.from_date!==null&&!validDate(a.from_date))||(a.to_date!==null&&!validDate(a.to_date)))return{error:'invalid_date',guidance:'Use valid ISO dates.'};
    const from=a.from_date&&(!window.from_date||a.from_date>window.from_date)?a.from_date:window.from_date??null;
    const until=a.to_date&&a.to_date<(window.to_date??todayKst())?a.to_date:window.to_date??todayKst();
    if(from&&from>until)return{error:'invalid_date_range',guidance:'The start date must not exceed the end date.'};
    const ranking=await retrieval(a.queries);
    activeSignal?.throwIfAborted();
    const filters={...a,faculty_ids:a.faculty_ids??[],from_date:from,to_date:until};
    result=remember(checkPapers(await repository.searchResearch(filters,activeSignal,ranking),filters));
   }else if(name==='search_faculty'){
    const a=agentToolSchemas.search_faculty.parse(input);
    const rows=await repository.searchFaculty({...a,queries:a.queries.map(normalizeText).filter(Boolean),university:a.university?normalizeText(a.university)||null:null},activeSignal);
    result=remember({...rows,faculty:validFaculty(rows.faculty)});
   }else if(name==='get_research'){
    const id=store.resolvePaper(agentToolSchemas.get_research.parse(input).research_id.trim());
    result=remember(checkPapers(await repository.getResearch(id,activeSignal)));
   }else if(name==='get_faculty'){
    const id=agentToolSchemas.get_faculty.parse(input).faculty_id;
    const rows=await repository.getFaculty(id,activeSignal);
    result=remember({...rows,faculty:validFaculty(rows.faculty).filter(f=>f.id===id)});
   }else result=await repository.getDirectoryStats(activeSignal);
  activeSignal?.throwIfAborted();outputChars+=JSON.stringify(result).length;memo.set(key,result);return result;
 }
 async function run(name:ToolName,input:Record<string,unknown>,toolSignal?:AbortSignal){
  if(!Object.hasOwn(toolDescriptions,name))return execute(name,input,toolSignal);
  const token=diagnostics?.startTool(name);
  try{
   const result=await execute(name,input,toolSignal);
   const rejected=Boolean(result&&typeof result==='object'&&'error' in result);
   if(!rejected)successes++;
   if(token!==undefined)diagnostics?.endTool(token,rejected?'rejected':'success',undefined,
    result && typeof result==='object'?('error' in result?String(result.error):'evidence_status' in result?String(result.evidence_status):undefined):undefined);
   return result;
  }catch(error){
   if(error instanceof z.ZodError){if(token!==undefined)diagnostics?.endTool(token,'rejected',undefined,'invalid_tool_input');return{error:'invalid_tool_input',guidance:'Use valid tool arguments.'};}
   const failure=chatFailure(error,{stage:'search',signal});failures.push(failure);
   if(token!==undefined)diagnostics?.endTool(token,'error',failure);
   if(signal?.aborted||(toolSignal?.aborted&&toolSignal.reason?.name==='AbortError'))throw error;
   return{error:failure.details.code,guidance:'The database lookup failed, not a zero-match result. Retry another lookup if useful; otherwise explain that the evidence could not be retrieved.'};
  }
 }
 const tools={
  search_research:tool({description:toolDescriptions.search_research,inputSchema:agentToolSchemas.search_research,execute:(input,{abortSignal})=>run('search_research',input,abortSignal)}),
  search_faculty:tool({description:toolDescriptions.search_faculty,inputSchema:agentToolSchemas.search_faculty,execute:(input,{abortSignal})=>run('search_faculty',input,abortSignal)}),
  get_research:tool({description:toolDescriptions.get_research,inputSchema:agentToolSchemas.get_research,execute:(input,{abortSignal})=>run('get_research',input,abortSignal)}),
  get_faculty:tool({description:toolDescriptions.get_faculty,inputSchema:agentToolSchemas.get_faculty,execute:(input,{abortSignal})=>run('get_faculty',input,abortSignal)}),
  get_directory_stats:tool({description:toolDescriptions.get_directory_stats,inputSchema:agentToolSchemas.get_directory_stats,execute:(input,{abortSignal})=>run('get_directory_stats',input,abortSignal)}),
 };
 return{tools,store,run,calls:()=>calls,outputChars:()=>outputChars,successes:()=>successes,failureCount:()=>failures.length,lastFailure:()=>failures.at(-1)};
}
