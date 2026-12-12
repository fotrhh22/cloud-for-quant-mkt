import { getFacultyProfile } from '@/lib/catalog';
export const dynamic='force-dynamic';
export async function GET(_request:Request,{params}:{params:Promise<{id:string}>}){
 const {id}=await params;
 if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))return Response.json({error:'Invalid faculty ID'},{status:400});
 try{const profile=await getFacultyProfile(id);if(!profile)return Response.json({error:'Faculty not found'},{status:404});return Response.json(profile,{headers:{'Cache-Control':'no-store'}});}
 catch{return Response.json({error:'Profile temporarily unavailable'},{status:503});}
}
