import { getFacultyProfile } from '@/lib/catalog';
import { cachedPublicJson, PublicDataError } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request,{params}:{params:Promise<{id:string}>}){
 const {id}=await params;
 if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))return Response.json({error:'Invalid faculty ID'},{status:400});
 return cachedPublicJson(request,`profile:${id.toLowerCase()}`,async()=>{const profile=await getFacultyProfile(id);if(!profile)throw new PublicDataError(404,'Faculty not found');return profile;},600);
}
