import { getResearchResults } from '@/lib/research';
import { researchQuery } from '@/lib/research-query';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){
 let filters;try{filters=researchQuery(request);}catch{return Response.json({error:'Invalid research filters'},{status:400});}
 filters.keywords.sort();
 return cachedPublicJson(request,'research:'+JSON.stringify(filters),()=>getResearchResults(filters));
}
