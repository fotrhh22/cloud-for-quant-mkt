import { neon } from '@neondatabase/serverless';
import { cachedPublicJson } from '@/lib/public-cache';
import { researchQuery } from '@/lib/research-query';

export const dynamic='force-dynamic';

export async function GET(request:Request) {
  const params=new URL(request.url).searchParams;
  const topic=params.get('topic') || '';
  const status=params.get('status') || '';
  const faculty=params.get('faculty') || '';
  const facet=params.get('facet')==='keywords';
  const term=(params.get('keywordQuery') || '').trim();
  let filters;
  try {
    filters=researchQuery(request);
    if ((topic && !/^T\d+$/.test(topic)) || !['','published','unconfirmed'].includes(status)
        || (faculty && !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i.test(faculty)) || term.length>100)
      throw new Error();
  } catch {
    return Response.json({error:'Invalid filters'},{status:400});
  }
  const {year,query,keywords,page}=filters;
  return cachedPublicJson(request,'ssrn-v2:'+JSON.stringify([params.get('years')==='1',year,query,keywords,page,topic,status,faculty,facet,term]),async()=>{
    const sql=neon(process.env.DATABASE_URL!,{fetchOptions:{signal:AbortSignal.timeout(15000)}});
    if(params.get('years')==='1'){
      const years=await sql.query('SELECT DISTINCT coalesce(posted_year,year) AS year FROM quant_mkt.ssrn_works WHERE active AND representative=id ORDER BY 1 DESC');
      return years.map(row=>row.year);
    }
    const where=`active AND id=representative
      AND ($1::integer IS NULL OR coalesce(posted_year,year)=$1)
      AND ($2='' OR topics @> ARRAY[$2]::text[])
      AND ($3='' OR (publication IS NOT NULL)=($3='published'))
      AND ($4='' OR strpos(search_text,lower($4))>0)
      AND ($5::uuid IS NULL OR (faculty @> ARRAY[$5]::uuid[] AND publication IS NULL))`;
    const args=[year,topic,status,query,faculty||null];
    if(facet){
      const rows=await sql.query(`WITH counts AS (
        SELECT k->>'id' id,min(k->>'name') name,count(*)::int AS count
        FROM quant_mkt.ssrn_works CROSS JOIN LATERAL jsonb_array_elements(article->'keywords') k
        WHERE ${where} AND strpos(lower(k->>'name'),lower($6))>0 GROUP BY 1)
        SELECT *,count(*) OVER()::int total FROM counts ORDER BY count DESC,name,id LIMIT 100`,[...args,term]);
      return {items:rows,total:rows[0]?.total??0};
    }
    const pageSize=20;
    const rows=await sql.query(`SELECT id,title,coalesce(posted_year,year) AS year,posted_year,article,publication,faculty,count(*) OVER()::int total
      FROM quant_mkt.ssrn_works WHERE ${where}
      AND (cardinality($6::text[])=0 OR EXISTS(SELECT FROM jsonb_array_elements(article->'keywords') k WHERE k->>'id'=ANY($6)))
      ORDER BY coalesce(posted_year,year) DESC,id LIMIT 20 OFFSET $7`,[...args,keywords,(page-1)*pageSize]);
    return {page,pageSize,total:rows[0]?.total??0,items:rows.map(r=>({
      id:r.id,title:r.title,year:r.year,yearSource:r.posted_year?'crossref':'openalex',publication:r.publication,facultyIds:r.faculty,
      journal:'SSRN',datePrecision:'year',url:r.article.url,abstract:r.article.abstract,
      keywords:r.article.keywords,authors:r.article.authors.map((a:{name:string})=>({name:a.name}))
    }))};
  });
}
