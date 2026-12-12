import { getDirectory } from '@/lib/catalog';
export const dynamic='force-dynamic';
export async function GET(){
 try{return Response.json(await getDirectory(),{headers:{'Cache-Control':'no-store'}});}
 catch{return Response.json({error:'Faculty directory temporarily unavailable'},{status:503});}
}
