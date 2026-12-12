import { getResearchMetadata } from '@/lib/research';
export const dynamic='force-dynamic';
export async function GET(){
 try{return Response.json(await getResearchMetadata(),{headers:{'Cache-Control':'no-store'}});}
 catch{return Response.json({error:'Research library temporarily unavailable'},{status:503});}
}
