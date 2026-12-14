import 'server-only';
import { neon } from '@neondatabase/serverless';
import type { Faculty, ResearchKeyword, FacultyProfile, FacultyResearchPage, Filters } from './data';

import { universities } from './universities';
import { normalize } from './data';
function database(){const url=process.env.DATABASE_URL;if(!url)throw new Error('Directory database is not configured');return neon(url,{fetchOptions:{signal:AbortSignal.timeout(12000)}});}
export async function getFacultyCards(scope:{university?:string;ids?:string[];keywords?:boolean;filters?:Filters}={}):Promise<Faculty[]>{
 const sql=database();
 const params:unknown[]=[scope.university??null,scope.ids??null,scope.keywords??false];
 const conditions=["($1::text IS NULL OR f.payload->>'university_id'=$1::text)","($2::uuid[] IS NULL OR f.faculty_id=ANY($2::uuid[]))"];
 const bind=(value:unknown)=>{params.push(value);return '$'+params.length;};
 const filters=scope.filters;
 if(filters?.universityIds.length)conditions.push(`f.payload->>'university_id'=ANY(${bind(filters.universityIds)}::text[])`);
 if(filters?.ranks.length){const ranks=filters.ranks.map(r=>({'Professor':'full','Associate Professor':'associate','Assistant Professor':'assistant'} as Record<string,string>)[r]??r);conditions.push(`f.payload->>'rank'=ANY(${bind(ranks)}::text[])`);}
 if(filters?.keywords.length)conditions.push(`EXISTS(SELECT 1 FROM jsonb_array_elements(COALESCE(f.payload->'keywords','[]'::jsonb)) k WHERE k->>'id'=ANY(${bind(filters.keywords)}::text[]))`);
 const terms=normalize(filters?.query??'').split(/\s+/).filter(Boolean);
 if(terms.length){const labels=bind(JSON.stringify(Object.fromEntries(universities.map(u=>[u.id,u.shortName]))));const words=bind(terms);conditions.push(`NOT EXISTS(SELECT 1 FROM unnest(${words}::text[]) w(term) WHERE strpos(replace(replace(lower(regexp_replace(normalize(concat_ws(' ',f.payload->>'name',CASE f.payload->>'rank' WHEN 'full' THEN 'Professor' WHEN 'associate' THEN 'Associate Professor' WHEN 'assistant' THEN 'Assistant Professor' ELSE f.payload->>'rank' END,du.payload->>'name',du.payload->>'business_school',${labels}::jsonb->>(f.payload->>'university_id'),(SELECT string_agg(k->>'name',' ') FROM jsonb_array_elements(COALESCE(f.payload->'keywords','[]'::jsonb)) k)),NFD),'[̀-ͯ]','','g')),'-',' '),'–',' '),w.term)=0)`);}
 const rows=await sql.query(`SELECT f.faculty_id::text AS id,f.payload->>'name' AS name,f.payload->>'university_id' AS university_id,f.payload->>'rank' AS rank,f.payload->>'title_raw' AS title,f.payload->>'official_profile_url' AS official_profile_url,f.payload#>>'{assets,photo,url}' AS photo_url,f.payload#>>'{assets,cv,url}' AS cv_url,f.payload#>>'{assets,personal_website,url}' AS website_url,f.payload->>'research_status' AS research_status,jsonb_array_length(COALESCE(f.payload->'research_works','[]'::jsonb)) AS research_count,CASE WHEN $3::boolean THEN f.payload->'keywords' ELSE '[]'::jsonb END AS keywords FROM quant_mkt.directory_faculty_records f JOIN quant_mkt.universities u ON u.id=f.university_id JOIN quant_mkt.directory_universities du ON du.university_id=f.university_id WHERE ${conditions.join(' AND ')} ORDER BY u.scope_order,f.payload->>'name'`,params);
 return rows.map(r=>({id:r.id,name:r.name,universityId:r.university_id,rank:({full:'Professor',associate:'Associate Professor',assistant:'Assistant Professor'} as Record<string,string>)[r.rank]??r.rank,title:r.title??'',phd:'',photoUrl:r.photo_url,websiteUrl:r.website_url,cvUrl:r.cv_url,officialProfileUrl:r.official_profile_url,keywords:r.keywords??[],about:null,summary:null,papers:[],researchStatus:r.research_status??'not_collected',researchCount:Number(r.research_count),assets:{photo:null,cv:null,personal_website:null},missingFields:[],issues:[],checkedOn:'',affiliationSource:{url:null,quote:'',checked_on:''}}));
}
export async function getFacultyKeywordOptions(query=''){
 const sql=database();const rows=await sql`WITH options AS (SELECT k->>'id' AS id,min(k->>'name') AS name FROM quant_mkt.directory_faculty_records f CROSS JOIN LATERAL jsonb_array_elements(COALESCE(f.payload->'keywords','[]'::jsonb)) k WHERE k->>'id' IS NOT NULL GROUP BY k->>'id'), matches AS (SELECT * FROM options WHERE ${query}='' OR strpos(lower(name),lower(${query}))>0) SELECT *,count(*) OVER()::integer AS total FROM matches ORDER BY name,id LIMIT 100`;
 return{options:rows.map(r=>({value:r.id,label:r.name})),total:Number(rows[0]?.total??0)};
}

type Work={id:string;title:string;year:number|null;abstract:string|null;venue:string;url:string;keywords?:ResearchKeyword[]};
function papers(works:Work[]):Faculty['papers']{return works.map(w=>({id:w.id,title:w.title,year:w.year,type:'Published',abstract:w.abstract,venue:w.venue,url:w.url,keywords:(w.keywords??[]).map(k=>({id:k.id,name:k.name}))}));}
export async function getFacultyResearchPage(id:string,offset=0,limit=20):Promise<FacultyResearchPage|null>{
 const sql=database();const rows=await sql`SELECT jsonb_array_length(COALESCE(payload->'research_works','[]'::jsonb)) AS total,COALESCE((SELECT jsonb_agg(w.value ORDER BY w.ordinality) FROM jsonb_array_elements(COALESCE(payload->'research_works','[]'::jsonb)) WITH ORDINALITY w WHERE w.ordinality>${offset} AND w.ordinality<=${offset+limit}),'[]'::jsonb) AS works FROM quant_mkt.directory_faculty_records WHERE faculty_id=${id}::uuid`;
 if(!rows.length)return null;const total=Number(rows[0].total);return{papers:papers(rows[0].works??[]),total,nextOffset:offset+limit<total?offset+limit:null};
}
export async function getFacultyProfile(id:string):Promise<FacultyProfile|null>{
 const sql=database();const rows=await sql`SELECT b.text_en,jsonb_array_length(COALESCE(f.payload->'research_works','[]'::jsonb)) AS total FROM quant_mkt.directory_faculty_records f LEFT JOIN quant_mkt.faculty_biographies b ON b.faculty_id=f.faculty_id WHERE f.faculty_id=${id}::uuid`;
 if(!rows.length)return null;return{total:Number(rows[0].total),bio:rows[0].text_en?{textEn:rows[0].text_en,textKo:'',sources:[],searchAttributionHtml:null}:null};
}
