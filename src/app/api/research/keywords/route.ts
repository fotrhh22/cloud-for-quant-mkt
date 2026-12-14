import { getResearchKeywords } from '@/lib/research';
import { researchQuery } from '@/lib/research-query';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){
 let filters;try{filters=researchQuery(request);}catch{return Response.json({error:'Invalid research filters'},{status:400});}
 const query=(new URL(request.url).searchParams.get('keywordQuery')??'').trim();if(query.length>100)return Response.json({error:'Keyword query too long'},{status:400});
 filters={...filters,keywords:[],page:1};
 return cachedPublicJson(request,'research-keywords:'+JSON.stringify([filters,query]),()=>getResearchKeywords(filters,query));
}
