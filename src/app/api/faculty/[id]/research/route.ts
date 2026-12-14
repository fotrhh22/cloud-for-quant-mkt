import { getFacultyResearchPage } from '@/lib/catalog';
import { cachedPublicJson, PublicDataError } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request,{params}:{params:Promise<{id:string}>}){
 const {id}=await params;const offset=new URL(request.url).searchParams.get('offset')??'0';
 if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)||!/^\d{1,6}$/.test(offset))return Response.json({error:'Invalid research request'},{status:400});
 return cachedPublicJson(request,`faculty-research:${id.toLowerCase()}:${Number(offset)}`,async()=>{const result=await getFacultyResearchPage(id,Number(offset));if(!result)throw new PublicDataError(404,'Faculty not found');return result;},600);
}
