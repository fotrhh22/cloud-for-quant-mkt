import { neon } from '@neondatabase/serverless';
import type { ContextFaculty, ContextPaper, ResearchSearch, FacultySearch } from './chat-context';

type IndexedPaper = ContextPaper & { people: ContextFaculty[] };
const query = (signal?: AbortSignal) => neon(process.env.DATABASE_URL!, {fetchOptions:{signal}});

// Only expand links after pagination. One HTTP round trip also returns the faculty cards.
const withFaculty = `
SELECT p.paper_id AS id,p.title,p.abstract,p.journal,p.year,p.publication_date::text,p.url,p.doi,p.keywords,
       CASE WHEN p.journal='SSRN' THEN (SELECT jsonb_build_object('posted_year',s.posted_year,
         'publication',s.publication) FROM quant_mkt.ssrn_works s WHERE s.id=substr(p.paper_id,6)) END AS ssrn,
       coalesce(l.people,'[]'::jsonb) people
FROM selected p CROSS JOIN LATERAL (
  SELECT jsonb_agg(jsonb_build_object('id',f.faculty_id,'name',f.name,'university',f.university,
          'rank',f.rank,'bio',null) ORDER BY f.faculty_id) people
  FROM quant_mkt.paper_faculty_map m JOIN quant_mkt.faculty_search f USING(faculty_id)
  WHERE m.paper_id=p.paper_id
) l ORDER BY p.score DESC,p.year DESC NULLS LAST,p.title,p.paper_id`;

export type SearchMode = 'keyword'|'vector'|'rrf'|'linear'|'coverage';
export type Retrieval = {mode:SearchMode; vector?:number[]};
export const EMBEDDING_MODEL = '@cf/baai/bge-m3';
export function validVector(value:unknown):value is number[] {
  return Array.isArray(value) && value.length===1024 && value.every(Number.isFinite) &&
    value.some(n=>n!==0);
}

const constraints = `
  (cardinality($2::uuid[])=0 OR p.paper_id IN (
      SELECT paper_id FROM quant_mkt.paper_faculty_map WHERE faculty_id=ANY($2::uuid[])))
  AND ($5::text IS NOT NULL OR p.published_id IS NULL OR
    (cardinality($2::uuid[])>0 AND NOT EXISTS(SELECT FROM quant_mkt.paper_faculty_map pm
      WHERE pm.paper_id=p.published_id AND pm.faculty_id=ANY($2::uuid[]))))
  AND coalesce(publication_date,make_date(year,1,1)) BETWEEN coalesce($3::date,'-infinity'::date) AND $4::date
  AND ($5::text IS NULL OR CASE WHEN EXISTS(
    SELECT FROM quant_mkt.paper_search j WHERE lower(j.journal)=lower(trim($5::text))
  ) THEN lower(p.journal)=lower(trim($5::text))
    ELSE strpos(lower(coalesce(p.journal,'')),lower(trim($5::text)))>0 END)`;
const order = 'score DESC,year DESC NULLS LAST,title,paper_id';

export function indexedStatement(count:number,mode:SearchMode='keyword') {
  const terms = Array.from({length:count},(_,i)=>`plainto_tsquery('english',($1::text[])[${i+1}])`);
  const filter = terms.map(t=>`search_vector @@ ${t}`).join(' OR ') || 'cardinality($1::text[])=0';
  const score = terms.length ? `greatest(${terms.map(t=>`ts_rank_cd(search_vector,${t})`).join(',')})` : '0';
  const keyword = `SELECT paper_id,year,title,${score} AS score FROM quant_mkt.paper_search p
    WHERE (${filter}) AND ${constraints}`;
  const vector = `SELECT paper_id,year,title, -(embedding <=> $8::vector) AS score
    FROM quant_mkt.paper_search p WHERE cardinality($1::text[])>0 AND ${constraints}
    AND embedding_model='${EMBEDDING_MODEL}' AND embedding IS NOT NULL AND embedding_hash IS NOT NULL`;
  // A fixed pool keeps ranks stable when paging. Never mix raw ts_rank and cosine scores.
  const lane = (sql:string)=>`SELECT paper_id,1.0/(50+row_number() OVER (ORDER BY ${order})) AS points
    FROM (${sql} ORDER BY ${order} LIMIT 20) candidates`;
  // Normalize each lane independently. A missing candidate contributes zero.
  const normalized = (sql:string)=>`SELECT paper_id,
    coalesce((score::float8-min(score) OVER ())/nullif(max(score) OVER ()-min(score) OVER (),0),1) AS strength
    FROM (${sql} ORDER BY ${order} LIMIT 20) candidates`;
  let ranked=mode==='vector'?vector:keyword;
  if(mode==='rrf')ranked=`
    SELECT p.paper_id,p.year,p.title,r.score FROM (
      SELECT paper_id,sum(points) AS score FROM (
        ${lane(keyword)} UNION ALL ${lane(vector)}
      ) ranks GROUP BY paper_id
    ) r JOIN quant_mkt.paper_search p USING(paper_id)`;
  if(mode==='linear'||mode==='coverage'){
    // Only evaluate lexical coverage for the union of the two top-20 pools.
    const coverage=(doc:string)=>`coalesce((SELECT avg((term=ANY(tsvector_to_array(${doc})))::int)
        FROM unnest(tsvector_to_array(to_tsvector('english',array_to_string($1::text[],' ')))) term),0)`;
    const score=mode==='linear'?'avg_score':`
      0.50*strongest + 0.35*${coverage("to_tsvector('english',p.title)")} + 0.15*${coverage("p.search_vector")}`;
    ranked=`SELECT p.paper_id,p.year,p.title,${score} AS score FROM (
      SELECT paper_id,sum(strength)/2 avg_score,max(strength) strongest FROM (
        ${normalized(keyword)} UNION ALL ${normalized(vector)}
      ) ranks GROUP BY paper_id
    ) r JOIN quant_mkt.paper_search p USING(paper_id)`;
  }
  return `WITH page AS MATERIALIZED (
    ${ranked} ORDER BY ${order} OFFSET $6 LIMIT $7
  ), selected AS (
    SELECT p.*,page.score FROM page JOIN quant_mkt.paper_search p USING(paper_id)
  ) ${withFaculty}`;
}
function unpack(rows:IndexedPaper[], limit:number) {
  const faculty=new Map<string,ContextFaculty>();
  const papers=rows.slice(0,limit).map(({people,...p})=>{
    for(const f of people)faculty.set(f.id,f);
    return {...p,faculty_ids:people.map(f=>f.id)};
  });
  return {papers,faculty:[...faculty.values()],has_more:rows.length>limit};
}

export async function indexedResearch(input:ResearchSearch,until:string,offset:number,limit:number,signal?:AbortSignal,retrieval?:Retrieval){
  const mode=input.queries.length && retrieval && validVector(retrieval.vector) ? retrieval.mode : 'keyword';
  const rows=await query(signal).query(indexedStatement(input.queries.length,mode),
    [input.queries,input.faculty_ids??[],input.from_date??null,until,input.journal??null,offset,limit+1,
     ...(mode==='keyword'?[]:[JSON.stringify(retrieval?.vector)])]);
  return {...unpack(rows as IndexedPaper[],limit),mode};
}

export async function indexedDetail(id:string,signal?:AbortSignal){
  const rows=await query(signal).query(`WITH selected AS (
    SELECT p.*,0 AS score FROM quant_mkt.paper_search p
    WHERE p.paper_id=$1 OR p.paper_id=(SELECT paper_id FROM quant_mkt.paper_search_sources WHERE source_key=$1)
       OR p.doi=lower(regexp_replace($1,'^(https?://(dx[.])?doi[.]org/|doi:)','','i'))
       OR p.paper_id IN (SELECT 'ssrn:'||s.id FROM quant_mkt.ssrn_works s
         WHERE s.active AND s.id=s.representative AND (
           lower(regexp_replace($1,'^(https?://(dx[.])?doi[.]org/|doi:)','','i'))=ANY(s.dois)
           OR s.id='https://openalex.org/'||upper(regexp_replace($1,'^https?://openalex.org/','','i'))))
       OR p.openalex_id=upper(regexp_replace($1,'^https?://openalex.org/','','i'))
    ORDER BY (p.paper_id=$1) DESC, (p.journal='SSRN') ASC, p.paper_id LIMIT 1
  ) ${withFaculty}`,[id]);
  return unpack(rows as IndexedPaper[],1);
}

export async function indexedFaculty(input:FacultySearch,offset:number,limit:number,signal?:AbortSignal){
  // Preserve substring and partial-name matches. Broad topical expansion belongs to Phase 6.
  return await query(signal).query(`SELECT faculty_id::text id,name,university,rank,bio FROM quant_mkt.faculty_search
    WHERE (cardinality($1::text[])=0 OR EXISTS(SELECT 1 FROM unnest($1::text[]) q
      WHERE strpos(lower(concat_ws(' ',name,university,business_school,bio)),lower(q))>0))
    AND ($2::text IS NULL OR strpos(lower(concat_ws(' ',university,business_school)),lower($2))>0)
    ORDER BY EXISTS(SELECT 1 FROM unnest($1::text[]) q WHERE strpos(lower(name),lower(q))>0) DESC,name
    OFFSET $3 LIMIT $4`,[input.queries,input.university??null,offset,limit+1]) as ContextFaculty[];
}
