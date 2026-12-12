import 'server-only';
import { neon } from '@neondatabase/serverless';
import type { ResearchMetadata, ResearchQuery, ResearchResults } from './research-types';

function database(){const url=process.env.DATABASE_URL;if(!url)throw new Error('Database is not configured');return neon(url);}

async function loadResearchMetadata():Promise<ResearchMetadata>{
 const sql=database();
 const [journals,periods,counts]=await sql.transaction([
  sql`SELECT j.id,j.name,count(a.id)::integer AS count,(SELECT jsonb_build_object('year',p.publication_year,'month',p.publication_month) FROM quant_mkt.journal_articles p WHERE p.journal_id=j.id AND p.is_research AND p.publication_month IS NOT NULL ORDER BY p.publication_year DESC,p.publication_month DESC LIMIT 1) AS latest_period FROM quant_mkt.marketing_journals j LEFT JOIN quant_mkt.journal_articles a ON a.journal_id=j.id AND a.is_research GROUP BY j.id,j.name ORDER BY j.name`,
  sql`SELECT publication_year AS year,publication_month AS month,count(*)::integer AS count FROM quant_mkt.journal_articles WHERE is_research GROUP BY publication_year,publication_month ORDER BY publication_year DESC,publication_month DESC NULLS LAST`,
  sql`SELECT count(*)::integer AS total,count(*) FILTER(WHERE EXISTS(SELECT 1 FROM quant_mkt.journal_article_faculty f WHERE f.article_id=a.id))::integer AS linked_total,max(collected_at)::text AS updated_at FROM quant_mkt.journal_articles a WHERE is_research`,
 ]);
 return{journals:journals.map(j=>({id:j.id,name:j.name,count:Number(j.count),latestPeriod:j.latest_period??null})),periods:periods.map(p=>({year:Number(p.year),month:p.month===null?null:Number(p.month),count:Number(p.count)})),total:Number(counts[0].total),linkedTotal:Number(counts[0].linked_total),updatedAt:counts[0].updated_at};
}

export async function getResearchResults(filters:ResearchQuery):Promise<ResearchResults>{
 const sql=database();const pageSize=20;
 const scope=`a.is_research AND ($1::integer IS NULL OR a.publication_year=$1::integer) AND ($2::integer IS NULL OR a.publication_month=$2::integer) AND ($3::text='' OR a.journal_id=$3::text) AND ($4::text='' OR a.search_document @@ websearch_to_tsquery('english',$4::text) OR strpos(lower(concat_ws(' ',a.title,a.abstract,(SELECT string_agg(k->>'name',' ') FROM jsonb_array_elements(a.keywords) k),(SELECT string_agg(u->>'name',' ') FROM jsonb_array_elements(a.authors) u))),lower($4::text))>0)`;
 const baseParams=[filters.year,filters.month,filters.journal,filters.query];
 const where=scope+` AND (cardinality($5::text[])=0 OR EXISTS(SELECT 1 FROM jsonb_array_elements(a.keywords) k WHERE k->>'id'=ANY($5::text[])))`;
 const params=[...baseParams,filters.keywords];
 const [counts,items,keywords]=await sql.transaction([
  sql.query(`SELECT count(*)::integer AS total FROM quant_mkt.journal_articles a WHERE ${where}`,params),
  sql.query(`SELECT a.id,a.title,a.abstract,a.doi,a.url,a.journal_id,j.name AS journal,a.publication_date::text AS date,a.publication_date_precision,a.publication_year,a.publication_month,a.volume,a.issue,a.authors,a.keywords,COALESCE((SELECT jsonb_agg(f.faculty_id::text ORDER BY f.author_position NULLS LAST,f.faculty_id) FROM quant_mkt.journal_article_faculty f JOIN quant_mkt.directory_faculty_records d ON d.faculty_id=f.faculty_id WHERE f.article_id=a.id),'[]'::jsonb) AS faculty_ids FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id WHERE ${where} ORDER BY a.publication_date DESC,a.title,a.id LIMIT $6::integer OFFSET $7::integer`,[...params,pageSize,(filters.page-1)*pageSize]),
  sql.query(`SELECT k->>'id' AS id,min(k->>'name') AS name,count(DISTINCT a.id)::integer AS count FROM quant_mkt.journal_articles a CROSS JOIN LATERAL jsonb_array_elements(a.keywords) k WHERE ${scope} AND k->>'id' IS NOT NULL GROUP BY k->>'id' ORDER BY count DESC,name,id`,baseParams),
 ]);
 return{keywords:keywords.map(k=>({id:k.id,name:k.name,count:Number(k.count)})),total:Number(counts[0].total),page:filters.page,pageSize,items:items.map(a=>({id:a.id,title:a.title,abstract:a.abstract,doi:a.doi,url:a.url,journalId:a.journal_id,journal:a.journal,date:a.date,datePrecision:a.publication_date_precision,year:Number(a.publication_year),month:a.publication_month===null?null:Number(a.publication_month),volume:a.volume,issue:a.issue,authors:a.authors??[],keywords:(a.keywords??[]).map((k:{id:string;name:string})=>({id:k.id,name:k.name})),facultyIds:a.faculty_ids??[]}))};
}

// Coalesce simultaneous option requests and avoid repeated count queries on each visit.
let metadataCache:{value:ResearchMetadata;expires:number}|null=null;
let metadataPending:Promise<ResearchMetadata>|null=null;
export async function getResearchMetadata():Promise<ResearchMetadata>{
 if(metadataCache&&metadataCache.expires>Date.now())return metadataCache.value;
 if(!metadataPending)metadataPending=loadResearchMetadata().then(value=>{metadataCache={value,expires:Date.now()+60000};return value;}).finally(()=>{metadataPending=null;});
 return metadataPending;
}
