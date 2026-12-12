import { neon } from '@neondatabase/serverless';
export type SearchPlan={faculty_queries:string[];research_queries:string[];related_queries?:string[];kind?:'bio'|'research'|'recommendations'|'counts';from_date?:string;to_date?:string};
export type ContextFaculty={id:string;name:string;university:string;rank:string;bio:string|null};
export type ContextPaper={id:string;title:string;abstract:string|null;journal:string;year:number|null;publication_date?:string|null;url:string;faculty_ids:string[];keywords:{id:string;name:string}[]};
export function todayKst(){return new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());}
function validDate(value:unknown):value is string{return typeof value==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(value)&&!Number.isNaN(Date.parse(value))&&new Date(value).toISOString().slice(0,10)===value;}
export function recentDateRange(question:string,today=todayKst()){
 const match=question.match(/최근\s*(\d{1,2})\s*년|(?:last|past)\s+(\d{1,2})\s+years?/i);if(!match||!validDate(today))return {};
 const years=Number(match[1]??match[2]);if(years<1||years>50)return {};
 const [year,month,day]=today.split('-').map(Number);const lastDay=new Date(Date.UTC(year-years,month,0)).getUTCDate();
 return{from_date:new Date(Date.UTC(year-years,month-1,Math.min(day,lastDay))).toISOString().slice(0,10),to_date:today};
}
export function validatePlan(value:Record<string,unknown>):SearchPlan{
 const clean=(v:unknown)=>Array.isArray(v)?[...new Set(v.filter((x):x is string=>typeof x==='string'&&x.trim().length>0&&x.length<=100).map(x=>x.trim()))].slice(0,4):[];
 const dates={...(validDate(value.from_date)?{from_date:value.from_date}:{}),...(validDate(value.to_date)?{to_date:value.to_date}:{})};
 if(dates.from_date&&dates.to_date&&dates.from_date>dates.to_date){delete dates.from_date;delete dates.to_date;}
 return{faculty_queries:clean(value.faculty_queries),research_queries:clean(value.research_queries),...(clean(value.related_queries).length?{related_queries:clean(value.related_queries)}:{}),...(['bio','research','recommendations','counts'].includes(String(value.kind))?{kind:value.kind as SearchPlan['kind']}:{ }),...dates};
}
export async function getChatContext(plan:SearchPlan){
 const sql=neon(process.env.DATABASE_URL!);
 const facultyRows=await sql.query(`SELECT f.faculty_id::text AS id,f.payload->>'name' AS name,u.payload->>'name' AS university,f.payload->>'title_raw' AS rank,b.text_en AS bio
 FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u ON u.university_id=f.university_id LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id
 WHERE EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(concat_ws(' ',f.payload->>'name',u.payload->>'name',u.payload->>'business_school')),lower(q))>0)
 OR EXISTS(SELECT 1 FROM unnest($2::text[]) q WHERE strpos(lower(concat_ws(' ',b.text_en,(SELECT string_agg(k->>'name',' ') FROM jsonb_array_elements(COALESCE(f.payload->'keywords','[]'::jsonb)) k))),lower(q))>0)
 ORDER BY CASE WHEN EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(f.payload->>'name'),lower(q))>0) THEN 0 ELSE 1 END,f.payload->>'name' LIMIT 10`,[plan.faculty_queries,plan.research_queries]);
 const facultyIds=facultyRows.map(f=>f.id);
 const paperRows=plan.kind==='bio'||plan.kind==='counts'?[]:await sql.query(`WITH raw_papers AS (
 SELECT 'faculty:'||(w->>'id') AS id,w->>'title' AS title,w->>'abstract' AS abstract,w->>'venue' AS journal,(w->>'year')::integer AS year,NULLIF(w->>'publication_date','')::date AS publication_date,w->>'url' AS url,ARRAY[f.faculty_id::text] AS faculty_ids,COALESCE(w->>'doi',w->>'id') AS source_key,
 COALESCE(w->'keywords',(SELECT jsonb_agg(jsonb_build_object('id',k->>'id','name',k->>'display_name')) FROM jsonb_array_elements(COALESCE(w->'openalex_keywords','[]'::jsonb)) k),'[]'::jsonb) AS keywords
 FROM quant_mkt.directory_faculty_records f CROSS JOIN LATERAL jsonb_array_elements(COALESCE(f.payload->'research_works','[]'::jsonb)) w
 UNION ALL
 SELECT 'journal:'||a.id::text,a.title,a.abstract,j.name,a.publication_year,a.publication_date,a.url,ARRAY(SELECT l.faculty_id::text FROM quant_mkt.journal_article_faculty l WHERE l.article_id=a.id),COALESCE(a.doi,a.openalex_id,a.id::text),a.keywords
 FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id WHERE a.is_research
 ), papers AS MATERIALIZED (
 SELECT *,CASE WHEN length(COALESCE(title,''))>0 THEN regexp_replace(lower(title),'[^[:alnum:]]','','g')||'|'||regexp_replace(lower(COALESCE(journal,'')),'[^[:alnum:]]','','g') ELSE source_key END AS dedup,
 setweight(to_tsvector('english',COALESCE(title,'')),'A')||setweight(to_tsvector('english',COALESCE(abstract,'')),'B')||to_tsvector('english',COALESCE(keywords::text,'')) AS search_doc
 FROM raw_papers WHERE ($4::date IS NULL OR COALESCE(publication_date,make_date(year,1,1))>=$4::date) AND COALESCE(publication_date,make_date(year,1,1))<=$5::date
 ), matched AS (
 SELECT *,COALESCE((SELECT max(ts_rank_cd(search_doc,plainto_tsquery('english',q))) FROM unnest($2::text[]) q),0) AS topic_score,
 COALESCE((SELECT max(ts_rank_cd(search_doc,plainto_tsquery('english',q))) FROM unnest($3::text[]) q),0) AS related_score
 FROM papers p WHERE (cardinality($2::text[])=0 AND p.faculty_ids && $1::text[]) OR EXISTS(SELECT 1 FROM unnest($2::text[]) q WHERE search_doc @@ plainto_tsquery('english',q))
 ), unique_papers AS (
 SELECT DISTINCT ON (dedup) * FROM matched ORDER BY dedup,cardinality(faculty_ids) DESC,length(COALESCE(abstract,'')) DESC
 ), selected AS (
 SELECT * FROM unique_papers ORDER BY related_score DESC,CASE WHEN $6::boolean AND cardinality(faculty_ids)>0 THEN 1 ELSE 0 END DESC,topic_score DESC,year DESC NULLS LAST,title LIMIT 24
 )
 SELECT id,title,left(abstract,8000) AS abstract,journal,year,publication_date::text,url,ARRAY(SELECT DISTINCT fid FROM papers m CROSS JOIN LATERAL unnest(m.faculty_ids) fid WHERE m.dedup=p.dedup) AS faculty_ids,keywords FROM selected p`,[facultyIds,plan.research_queries,plan.related_queries??[],plan.from_date??null,plan.to_date??todayKst(),plan.kind==='recommendations']);
 const linkedIds=[...new Set([...paperRows.flatMap(p=>p.faculty_ids??[]),...facultyIds])];
 const [people,stats]=await sql.transaction([
  sql`SELECT f.faculty_id::text AS id,f.payload->>'name' AS name,u.payload->>'name' AS university,f.payload->>'title_raw' AS rank,b.text_en AS bio FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u ON u.university_id=f.university_id LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id WHERE f.faculty_id::text=ANY(${linkedIds}::text[]) ORDER BY array_position(${linkedIds}::text[],f.faculty_id::text) LIMIT 36`,
  sql`SELECT (SELECT count(*)::integer FROM quant_mkt.directory_universities) AS universities,(SELECT count(*)::integer FROM quant_mkt.directory_faculty_records) AS faculty,(SELECT count(*)::integer FROM quant_mkt.journal_articles WHERE is_research) AS journal_papers`,
 ]);
 return{faculty:people as ContextFaculty[],papers:paperRows as ContextPaper[],stats:stats[0],...(plan.from_date||plan.to_date?{period:{from:plan.from_date??null,to:plan.to_date??todayKst()}}:{}),scope:'Retrieved candidates are bounded, not exhaustive. A missing faculty link means unlinked, not that the author is absent from the full roster. Year-only publication dates are treated as January 1 for filtering.'};
}

// Bound only the material sent to the model; stored records remain complete.
export function compactChatContext(plan:SearchPlan,context:Awaited<ReturnType<typeof getChatContext>>){
 const bio=plan.kind==='bio';const recommendations=plan.kind==='recommendations';
 const limit=bio||plan.kind==='counts'?0:recommendations?12:8;
 const chosen:ContextPaper[]=[];
 if(recommendations){
  const represented=new Set<string>();
  for(const paper of context.papers)if(paper.faculty_ids.some(id=>!represented.has(id))&&chosen.length<limit){chosen.push(paper);paper.faculty_ids.forEach(id=>represented.add(id));}
 }
 for(const paper of context.papers)if(chosen.length<limit&&!chosen.includes(paper))chosen.push(paper);
 let remaining=22000;
 const papers=chosen.map(paper=>{
  const max=Math.min(remaining,recommendations?1600:3000);const abstract=paper.abstract?.slice(0,Math.max(0,max))||null;
  remaining-=abstract?.length??0;
  return{...paper,abstract,abstract_truncated:Boolean(paper.abstract&&abstract!==paper.abstract),keywords:paper.keywords.slice(0,8)};
 });
 const linked=new Set(papers.flatMap(p=>p.faculty_ids));
 const order=new Map([...linked].map((id,index)=>[id,index]));
 const faculty=context.faculty.filter(f=>bio||!papers.length||linked.has(f.id)||plan.faculty_queries.some(q=>f.name.toLowerCase().includes(q.toLowerCase()))).sort((a,b)=>(order.get(a.id)??999)-(order.get(b.id)??999)).slice(0,36).map(f=>({...f,bio:f.bio?.slice(0,bio?2400:400)??null}));
 return{...context,faculty,papers};
}
