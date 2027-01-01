import { tool } from 'ai';
import { z } from 'zod';
import { chatFailure, type ChatDiagnostics } from './chat-diagnostics';
import type { ChatError } from './chat-provider';
import { chatRepository, recentDateRange, todayKst, validDate, type ChatRepository, type ContextFaculty, type ContextPaper } from './chat-context';

export const MAX_LOOKUPS=5;
const queryList=z.array(z.string().min(1).max(120)).max(6);
const date=z.string().nullable().describe('ISO YYYY-MM-DD, or null for no lower bound / today as the upper bound.');
const page={offset:z.number().int().min(0).max(200).describe('Use 0 first; use next_offset to request another page.'),limit:z.number().int().min(1).max(12).describe('Results per page, normally 4–6; maximum 12.')};
export const agentToolSchemas={
 search_research:z.object({queries:queryList.describe('English alternative search phrases. OR between phrases, AND between words in one phrase. For a professor’s recent work, use faculty_ids and queries: [] without a name or wildcard.'),faculty_ids:z.array(z.string().uuid()).max(12).nullable().describe('Only IDs returned by faculty tools, or null for all faculty.'),from_date:date,to_date:date,journal:z.string().max(180).nullable().describe('Journal name substring, or null for all stored journals.'),...page}),
 search_faculty:z.object({queries:queryList.describe('Alternative names, university names or short English Bio phrases; empty array browses the roster.'),university:z.string().max(180).nullable().describe('University or business school name substring, or null.'),...page}),
 get_research:z.object({research_id:z.string().min(1).max(500).describe('A paper ID, DOI, OpenAlex ID, or P-reference returned by a tool in this turn. For a previous turn, find the title again first.')}),
 get_faculty:z.object({faculty_id:z.string().uuid().describe('Exact faculty ID returned by a search or paper result.')}),
 get_directory_stats:z.object({}),
};
export const toolDescriptions={
 search_research:'Search ALL stored faculty publications AND the six-journal library by title, abstract and OpenAlex keywords. Use this to discover research and its linked professors, including work not described in Bio. Prefer several short English synonyms over one long phrase with every user requirement. Results contain stable P-references, abstracts (possibly shortened), and verified linked faculty names. They are candidates, not conclusions. Read the results and decide whether they answer the question. If matches are sparse or irrelevant, reformulate, broaden synonyms, inspect another page, or combine with faculty search; keep the user’s requested dates. Use get_research when methods/findings need more abstract detail. Missing faculty links do NOT establish that an author is absent from the roster.',
 search_faculty:'Find professors by name, university, and stored English Bio; useful for identity, background, affiliation and interests explicitly mentioned in Bio. This does not search their publication text, so a zero result does NOT establish absence of related research. For interest-based discovery, also use search_research. Returned faculty IDs can filter a research search; get_faculty retrieves a longer biography.',
 get_research:'Inspect ONE retrieved paper’s longer stored abstract, journal, date, keywords and linked faculty. Use before making detailed method or result claims when the search snippet is insufficient. This provides stored abstracts, NOT full text and NOT external web access. Resolve a paper ID or P-reference returned in this turn; never invent IDs. No faculty link means unlinked, not proof that no matching professor exists.',
 get_faculty:'Read ONE verified professor’s stored biography and current directory affiliation. Useful for education/career/background or explaining research fit beyond one paper. This does not list publications; use search_research with faculty_ids for that. Do not infer degrees or appointments from coauthors.',
 get_directory_stats:'Get exact counts of universities, faculty and research articles in the six-journal library. Use for count questions instead of extrapolating from a limited search page. Journal article count is not the total of all faculty publications.',
};
export type ToolName=keyof typeof agentToolSchemas;
export class EvidenceStore{
 faculty=new Map<string,ContextFaculty>();papers=new Map<string,ContextPaper&{ref:string}>();private aliases=new Map<string,string>();private identities=new Map<string,string>();
 register<T extends {faculty?:ContextFaculty[];papers?:ContextPaper[]}>(result:T){
  for(const person of result.faculty??[]){const old=this.faculty.get(person.id);this.faculty.set(person.id,{...person,bio:(person.bio?.length??0)>=(old?.bio?.length??0)?person.bio:old?.bio??null});}
  const papers=(result.papers??[]).map(paper=>{
   const identity=(paper.title+'|'+paper.journal).normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}|]/gu,'');
   const ref=this.identities.get(identity)??`P${this.papers.size+1}`;const old=this.papers.get(ref);
   const saved={...paper,ref,faculty_ids:[...new Set([...(old?.faculty_ids??[]),...paper.faculty_ids])],abstract:(paper.abstract?.length??0)>=(old?.abstract?.length??0)?paper.abstract:old?.abstract??null};
   this.papers.set(ref,saved);this.identities.set(identity,ref);this.aliases.set(paper.id,ref);if(paper.doi)this.aliases.set(paper.doi,ref);
   return{...paper,ref,faculty_ids:saved.faculty_ids};
  });
  return{...result,...(result.papers?{papers}:{})};
 }
 resolvePaper(id:string){return this.papers.get(this.aliases.get(id)??id)?.id??id;}
 finalize(text:string){
  const cited=new Set(Array.from(text.matchAll(/\[(P\d+)\]/g),match=>match[1]));
  const selected=[...this.papers.values()].filter(p=>cited.has(p.ref));
  const facultyIds=new Set(selected.flatMap(p=>p.faculty_ids));
  for(const f of this.faculty.values())if(text.toLowerCase().includes(f.name.toLowerCase()))facultyIds.add(f.id);
  return{text:text.replace(/\[(P\d+)\]/g,(match,ref)=>this.papers.has(ref)?match:'').slice(0,18000),facultyIds:[...facultyIds].filter(id=>this.faculty.has(id)),papers:selected.filter(p=>{try{const u=new URL(p.url);return ['https:','http:'].includes(u.protocol)&&!u.username&&!u.password;}catch{return false;}}).map(p=>({id:p.id,ref:p.ref,title:p.title,url:p.url}))};
 }
}
export function createAgentTools({question,store,signal,repository=chatRepository,onTool=()=>{},diagnostics}:{question:string;store:EvidenceStore;signal?:AbortSignal;repository?:ChatRepository;onTool?:(name:ToolName)=>void;diagnostics?:ChatDiagnostics}){
 let calls=0;let outputChars=0;let successes=0;const failures:ChatError[]=[];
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
    a.queries=a.queries.map(q=>q.trim()).filter(q=>q&&q!=='*'&&!a.faculty_ids?.some(id=>store.faculty.get(id)?.name.toLowerCase()===q.toLowerCase()));
    if((a.from_date&&!validDate(a.from_date))||(a.to_date&&!validDate(a.to_date)))return{error:'invalid_date',guidance:'Use valid ISO dates.'};
    const from=a.from_date&&(!window.from_date||a.from_date>window.from_date)?a.from_date:window.from_date??null;
    const until=a.to_date&&a.to_date<(window.to_date??todayKst())?a.to_date:window.to_date??todayKst();
    if(from&&from>until)return{error:'invalid_date_range',guidance:'The start date must not exceed the end date.'};
    result=remember(await repository.searchResearch({...a,faculty_ids:a.faculty_ids??[],from_date:from,to_date:until},activeSignal));
   }else if(name==='search_faculty')result=remember(await repository.searchFaculty(agentToolSchemas.search_faculty.parse(input),activeSignal));
   else if(name==='get_research')result=remember(await repository.getResearch(store.resolvePaper(agentToolSchemas.get_research.parse(input).research_id),activeSignal));
   else if(name==='get_faculty')result=remember(await repository.getFaculty(agentToolSchemas.get_faculty.parse(input).faculty_id,activeSignal));
   else result=await repository.getDirectoryStats(activeSignal);
  activeSignal?.throwIfAborted();outputChars+=JSON.stringify(result).length;memo.set(key,result);return result;
 }
 async function run(name:ToolName,input:Record<string,unknown>,toolSignal?:AbortSignal){
  if(!Object.hasOwn(toolDescriptions,name))return execute(name,input,toolSignal);
  const token=diagnostics?.startTool(name);
  try{
   const result=await execute(name,input,toolSignal);
   const rejected=Boolean(result&&typeof result==='object'&&'error' in result);
   if(!rejected)successes++;
   if(token!==undefined)diagnostics?.endTool(token,rejected?'rejected':'success');
   return result;
  }catch(error){
   if(error instanceof z.ZodError){if(token!==undefined)diagnostics?.endTool(token,'rejected');return{error:'invalid_tool_input',guidance:'Use valid tool arguments.'};}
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
