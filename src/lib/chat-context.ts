import { neon } from '@neondatabase/serverless';
export type SearchPlan={faculty_queries:string[];research_queries:string[];kind?:'bio'|'research'|'recommendations'|'counts'};
export type ContextFaculty={id:string;name:string;university:string;rank:string;bio:string|null};
export type ContextPaper={id:string;title:string;abstract:string|null;journal:string;year:number|null;url:string;faculty_ids:string[];keywords:{id:string;name:string}[]};
export function validatePlan(value:Record<string,unknown>):SearchPlan{
 const clean=(v:unknown)=>Array.isArray(v)?[...new Set(v.filter((x):x is string=>typeof x==='string'&&x.trim().length>0&&x.length<=100).map(x=>x.trim()))].slice(0,4):[];
 return{faculty_queries:clean(value.faculty_queries),research_queries:clean(value.research_queries),...(['bio','research','recommendations','counts'].includes(String(value.kind))?{kind:value.kind as SearchPlan['kind']}:{})};
}
export async function getChatContext(plan:SearchPlan){
 const sql=neon(process.env.DATABASE_URL!);
 const facultyRows=await sql.query(`SELECT f.faculty_id::text AS id,f.payload->>'name' AS name,u.payload->>'name' AS university,f.payload->>'title_raw' AS rank,b.text_en AS bio
 FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u ON u.university_id=f.university_id LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id
 WHERE EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(concat_ws(' ',f.payload->>'name',u.payload->>'name',u.payload->>'business_school')),lower(q))>0)
 OR EXISTS(SELECT 1 FROM unnest($2::text[]) q WHERE strpos(lower(concat_ws(' ',b.text_en,(SELECT string_agg(k->>'name',' ') FROM jsonb_array_elements(COALESCE(f.payload->'keywords','[]'::jsonb)) k))),lower(q))>0)
 ORDER BY CASE WHEN EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(f.payload->>'name'),lower(q))>0) THEN 0 ELSE 1 END,f.payload->>'name' LIMIT 10`,[plan.faculty_queries,plan.research_queries]);
 const facultyIds=facultyRows.map(f=>f.id);
 const paperRows=plan.kind==='bio'||plan.kind==='counts'?[]:await sql.query(`WITH papers AS (
 SELECT 'faculty:'||(w->>'id') AS id,w->>'title' AS title,w->>'abstract' AS abstract,w->>'venue' AS journal,(w->>'year')::integer AS year,w->>'url' AS url,ARRAY[f.faculty_id::text] AS faculty_ids,COALESCE(w->>'doi',w->>'id') AS dedup,
 COALESCE(w->'keywords',(SELECT jsonb_agg(jsonb_build_object('id',k->>'id','name',k->>'display_name')) FROM jsonb_array_elements(COALESCE(w->'openalex_keywords','[]'::jsonb)) k),'[]'::jsonb) AS keywords
 FROM quant_mkt.directory_faculty_records f CROSS JOIN LATERAL jsonb_array_elements(COALESCE(f.payload->'research_works','[]'::jsonb)) w
 UNION ALL
 SELECT 'journal:'||a.id::text,a.title,a.abstract,j.name,a.publication_year,a.url,ARRAY(SELECT l.faculty_id::text FROM quant_mkt.journal_article_faculty l WHERE l.article_id=a.id),COALESCE(a.doi,a.openalex_id,a.id::text),a.keywords
 FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id WHERE a.is_research
 ), matched AS (
 SELECT * FROM papers p WHERE p.faculty_ids && $1::text[] OR EXISTS(SELECT 1 FROM unnest($2::text[]) q WHERE to_tsvector('english',concat_ws(' ',p.title,p.abstract,p.keywords::text)) @@ plainto_tsquery('english',q))
 ), unique_papers AS (
 SELECT DISTINCT ON (dedup) * FROM matched ORDER BY dedup,cardinality(faculty_ids) DESC
 ), selected AS (SELECT * FROM unique_papers p ORDER BY CASE WHEN EXISTS(SELECT 1 FROM unnest($2::text[]) q WHERE to_tsvector('english',concat_ws(' ',p.title,p.abstract,p.keywords::text)) @@ plainto_tsquery('english',q)) THEN 0 ELSE 1 END,year DESC NULLS LAST,title LIMIT 18)
 SELECT id,title,left(abstract,8000) AS abstract,journal,year,url,ARRAY(SELECT DISTINCT fid FROM matched m CROSS JOIN LATERAL unnest(m.faculty_ids) fid WHERE m.dedup=p.dedup) AS faculty_ids,keywords FROM selected p`,[facultyIds,plan.research_queries]);
 const linkedIds=[...new Set([...facultyIds,...paperRows.flatMap(p=>p.faculty_ids??[])])];
 const [people,stats]=await sql.transaction([
  sql`SELECT f.faculty_id::text AS id,f.payload->>'name' AS name,u.payload->>'name' AS university,f.payload->>'title_raw' AS rank,b.text_en AS bio FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.directory_universities u ON u.university_id=f.university_id LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id WHERE f.faculty_id::text=ANY(${linkedIds}::text[]) ORDER BY f.payload->>'name' LIMIT 18`,
  sql`SELECT (SELECT count(*)::integer FROM quant_mkt.directory_universities) AS universities,(SELECT count(*)::integer FROM quant_mkt.directory_faculty_records) AS faculty,(SELECT count(*)::integer FROM quant_mkt.journal_articles WHERE is_research) AS journal_papers`,
 ]);
 return{faculty:people as ContextFaculty[],papers:paperRows as ContextPaper[],stats:stats[0],scope:'All stored faculty publications and the six-journal library. Retrieved candidates are bounded, not an exhaustive ranking.'};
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
 const faculty=context.faculty.filter(f=>bio||!papers.length||linked.has(f.id)||plan.faculty_queries.some(q=>f.name.toLowerCase().includes(q.toLowerCase()))).slice(0,18).map(f=>({...f,bio:f.bio?.slice(0,bio?2400:600)??null}));
 return{...context,faculty,papers};
}
