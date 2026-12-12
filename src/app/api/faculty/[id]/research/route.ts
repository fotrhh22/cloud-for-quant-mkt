import { getFacultyResearch } from '@/lib/catalog';
export const dynamic='force-dynamic';
export async function GET(_request:Request,{params}:{params:Promise<{id:string}>}){
 const {id}=await params;
 if(!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))return Response.json({error:'Invalid faculty ID'},{status:400});
 try{
  const papers=await getFacultyResearch(id);
  if(!papers)return Response.json({error:'Faculty not found'},{status:404});
  return Response.json({papers},{headers:{'Cache-Control':'no-store'}});
 }catch{return Response.json({error:'Research temporarily unavailable'},{status:503});}
}
