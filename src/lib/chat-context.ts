import { type Retrieval, indexedDetail, indexedFaculty, indexedResearch } from './chat-search-index';
import { neon } from '@neondatabase/serverless';
const useIndex=()=>process.env.COPILOT_SEARCH_INDEX!=='0';
export type ContextFaculty={id:string;name:string;university:string;rank:string;bio:string|null};
export type ContextPaper={ssrn?:{posted_year:number|null;publication:{journal:string;year:number|null;doi:string|null}|null}|null;id:string;title:string;abstract:string|null;journal:string;year:number|null;publication_date:string|null;url:string;doi:string|null;faculty_ids:string[];keywords:{id:string;name:string}[]};
export type ResearchSearch={queries:string[];faculty_ids?:string[];from_date?:string|null;to_date?:string|null;journal?:string|null;offset?:number;limit?:number};
export type FacultySearch={queries:string[];university?:string|null;offset?:number;limit?:number};
export function todayKst(){return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());}
export function validDate(value:unknown):value is string{return typeof value==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(value)&&!Number.isNaN(Date.parse(value))&&new Date(value).toISOString().slice(0,10)===value;}
export function recentDateRange(question:string,today=todayKst()){
 const match=question.match(/최근\s*(\d{1,2})\s*년|(?:last|past)\s+(\d{1,2})\s+years?/i);if(!match||!validDate(today))return {};
 const years=Number(match[1]??match[2]);if(years<1||years>50)return {};
 const [year,month,day]=today.split('-').map(Number);const lastDay=new Date(Date.UTC(year-years,month,0)).getUTCDate();
 return{from_date:new Date(Date.UTC(year-years,month-1,Math.min(day,lastDay))).toISOString().slice(0,10),to_date:today};
}
const paperCte=`WITH raw_papers AS (
 SELECT 'faculty:'||(w->>'id') AS id,w->>'id' AS source_id,w->>'title' AS title,w->>'abstract' AS abstract,w->>'venue' AS journal,(w->>'year')::integer AS year,NULLIF(w->>'publication_date','')::date AS publication_date,w->>'url' AS url,w->>'doi' AS doi,ARRAY[f.faculty_id::text] AS faculty_ids,
 COALESCE(w->'keywords',(SELECT jsonb_agg(jsonb_build_object('id',k->>'id','name',k->>'display_name')) FROM jsonb_array_elements(COALESCE(w->'openalex_keywords','[]'::jsonb)) k),'[]'::jsonb) AS keywords
 FROM quant_mkt.directory_faculty_records f CROSS JOIN LATERAL jsonb_array_elements(COALESCE(f.payload->'research_works','[]'::jsonb)) w
 UNION ALL
 SELECT 'journal:'||a.id::text,a.openalex_id,a.title,a.abstract,j.name,a.publication_year,a.publication_date,a.url,a.doi,ARRAY(SELECT l.faculty_id::text FROM quant_mkt.journal_article_faculty l WHERE l.article_id=a.id),a.keywords
 FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id WHERE a.is_research
 ), papers AS MATERIALIZED (
 SELECT *,CASE WHEN length(COALESCE(title,''))>0 THEN regexp_replace(lower(title),'[^[:alnum:]]','','g')||'|'||regexp_replace(lower(COALESCE(journal,'')),'[^[:alnum:]]','','g') ELSE id END AS dedup,
 setweight(to_tsvector('english',COALESCE(title,'')),'A')||setweight(to_tsvector('english',COALESCE(abstract,'')),'B')||to_tsvector('english',COALESCE(keywords::text,'')) AS search_doc
 FROM raw_papers
 )`;
const paperColumns=`id,title,abstract,journal,year,publication_date::text,url,doi,ARRAY(SELECT DISTINCT fid FROM papers m CROSS JOIN LATERAL unnest(m.faculty_ids) fid WHERE m.dedup=p.dedup) AS faculty_ids,keywords`;
const facultyColumns=`f.faculty_id::text AS id,f.payload->>'name' AS name,u.payload->>'name' AS university,f.payload->>'title_raw' AS rank,b.text_en AS bio`;
const facultyFrom=`quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u ON u.university_id=f.university_id LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id`;
function database(signal?:AbortSignal){signal?.throwIfAborted();return neon(process.env.DATABASE_URL!,{fetchOptions:{signal}});}
export function bioExcerpt(bio:string|null,queries:string[]){
 if(!bio||bio.length<=360)return bio;
 const text=bio.toLowerCase();
 const terms=queries.flatMap(q=>[q,...q.split(/\s+/)]).filter(t=>t.length>=3);
 const match=terms.map(t=>text.indexOf(t.toLowerCase())).find(i=>i>=0)??0;
 const start=Math.max(0,Math.min(match-90,bio.length-358));
 return (start?'…':'')+bio.slice(start,start+358)+(start+358<bio.length?'…':'');
}
function compactPaper(row:ContextPaper,abstractLimit:number){return{...row,abstract:row.abstract?.slice(0,abstractLimit)||null,abstract_truncated:Boolean(row.abstract&&row.abstract.length>abstractLimit),keywords:(row.keywords??[]).slice(0,5)};}
async function linkedFaculty(ids:string[],signal?:AbortSignal){
 if(!ids.length)return [] as ContextFaculty[];
 const rows=await database(signal).query(`SELECT ${facultyColumns} FROM ${facultyFrom} WHERE f.faculty_id::text=ANY($1::text[]) ORDER BY array_position($1::text[],f.faculty_id::text)`,[[...new Set(ids)]]);
 return (rows as ContextFaculty[]).map(f=>({...f,bio:null}));
}
export async function searchResearch(input:ResearchSearch,signal?:AbortSignal,retrieval?:Retrieval){
 const limit=Math.max(1,Math.min(12,input.limit??8));const offset=Math.max(0,Math.min(200,input.offset??0));
 const indexed=useIndex()?await indexedResearch(input,input.to_date??todayKst(),offset,limit,signal,retrieval):null;
 const rows=indexed?.papers??await database(signal).query(`${paperCte}, matched AS (
 SELECT *,COALESCE((SELECT max(ts_rank_cd(search_doc,plainto_tsquery('english',q))) FROM unnest($1::text[]) q),0) AS score FROM papers p
 WHERE (cardinality($1::text[])=0 OR EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE search_doc @@ plainto_tsquery('english',q)))
 AND (cardinality($2::text[])=0 OR EXISTS(SELECT 1 FROM papers m WHERE m.dedup=p.dedup AND m.faculty_ids && $2::text[]))
 AND ($3::date IS NULL OR COALESCE(publication_date,make_date(year,1,1))>=$3::date)
 AND COALESCE(publication_date,make_date(year,1,1))<=$4::date
 AND ($5::text IS NULL OR strpos(lower(COALESCE(journal,'')),lower($5::text))>0)
 ), unique_papers AS (SELECT DISTINCT ON(dedup) * FROM matched ORDER BY dedup,score DESC,length(COALESCE(abstract,'')) DESC), selected AS (
 SELECT * FROM unique_papers ORDER BY score DESC,year DESC NULLS LAST,title OFFSET $6 LIMIT $7)
 SELECT ${paperColumns} FROM selected p`,[input.queries,input.faculty_ids??[],input.from_date??null,input.to_date??todayKst(),input.journal??null,offset,limit+1]);
 const papers=(rows as ContextPaper[]).slice(0,limit).map(p=>compactPaper(p,500));
 const faculty=indexed?.faculty??await linkedFaculty(papers.flatMap(p=>p.faculty_ids),signal);
 const has_more=indexed?.has_more??(rows.length>limit);
 return{papers,faculty,has_more,next_offset:has_more?offset+limit:null,applied_filters:{...input,limit,offset,to_date:input.to_date??todayKst()},scope:(indexed && indexed.mode!=='keyword' ? 'Ranked '+indexed.mode+' candidates. Semantic matches may lack the exact terms. Verify relevance before citing.' : 'Candidates ranked by text relevance, not an exhaustive review. Queries are alternatives (OR); words within each phrase are combined (AND).')+' Missing faculty links mean unlinked, not absent from the roster. Year-only dates are filtered as January 1. Use get_research for longer abstracts or change the queries for another search.'};
}
export async function searchFaculty(input:FacultySearch,signal?:AbortSignal){
 const limit=Math.max(1,Math.min(12,input.limit??8));const offset=Math.max(0,Math.min(200,input.offset??0));
 const rows=useIndex()?await indexedFaculty(input,offset,limit,signal):await database(signal).query(`SELECT ${facultyColumns} FROM ${facultyFrom}
 WHERE (cardinality($1::text[])=0 OR EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(concat_ws(' ',f.payload->>'name',u.payload->>'name',u.payload->>'business_school',b.text_en)),lower(q))>0))
 AND ($2::text IS NULL OR strpos(lower(concat_ws(' ',u.payload->>'name',u.payload->>'business_school')),lower($2::text))>0)
 ORDER BY CASE WHEN EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(f.payload->>'name'),lower(q))>0) THEN 0 ELSE 1 END,f.payload->>'name' OFFSET $3 LIMIT $4`,[input.queries,input.university??null,offset,limit+1]);
 return{faculty:(rows as ContextFaculty[]).slice(0,limit).map(f=>({...f,bio:bioExcerpt(f.bio,input.queries)})),has_more:rows.length>limit,next_offset:rows.length>limit?offset+limit:null,scope:'Names, university and stored English biographies only. For research interests, search_research can find evidence beyond Bio wording. Use get_faculty for complete stored Bio.'};
}
export async function getResearch(id:string,signal?:AbortSignal){
 const indexed=useIndex()?await indexedDetail(id,signal):null;
 const rows=indexed?.papers??await database(signal).query(`${paperCte}, selected AS (SELECT * FROM papers WHERE id=$1 OR source_id=$1 OR lower(regexp_replace(COALESCE(doi,''),'^https?://(dx\\.)?doi.org/','','i'))=lower(regexp_replace($1,'^https?://(dx\\.)?doi.org/','','i')) ORDER BY length(COALESCE(abstract,'')) DESC LIMIT 1)
 SELECT ${paperColumns} FROM selected p`,[id]);
 const papers=(rows as ContextPaper[]).map(p=>compactPaper(p,10000));
 return{papers,faculty:indexed?.faculty??await linkedFaculty(papers.flatMap(p=>p.faculty_ids),signal),scope:'Stored metadata and abstract only, not the full article. Missing abstracts or author links must not be inferred.'};
}
export async function getFaculty(id:string,signal?:AbortSignal){
 const rows=await database(signal).query(`SELECT ${facultyColumns} FROM ${facultyFrom} WHERE f.faculty_id::text=$1 LIMIT 1`,[id]);
 return{faculty:(rows as ContextFaculty[]).map(f=>({...f,bio:f.bio?.slice(0,6000)??null})),scope:'Stored English biography and current roster affiliation. To see this person’s work, call search_research with their faculty_id.'};
}
export async function getDirectoryStats(signal?:AbortSignal){
 const rows=await database(signal).query(`SELECT (SELECT count(*)::integer FROM quant_mkt.directory_universities) AS universities,(SELECT count(*)::integer FROM quant_mkt.directory_faculty_records) AS faculty,(SELECT count(*)::integer FROM quant_mkt.journal_articles WHERE is_research) AS journal_papers,(SELECT count(*)::integer FROM quant_mkt.ssrn_works WHERE active AND id=representative) AS ssrn_posts`);
 return{...rows[0],scope:'Directory, journal and SSRN counts. SSRN posts can overlap with publications. journal_papers is not the total number of papers across all faculty.'};
}
export const chatRepository={searchResearch,searchFaculty,getResearch,getFaculty,getDirectoryStats};
export type ChatRepository=typeof chatRepository;
