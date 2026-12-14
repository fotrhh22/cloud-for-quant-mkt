import { getFacultyKeywordOptions } from '@/lib/catalog';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){const query=(new URL(request.url).searchParams.get('q')??'').trim();if(query.length>100)return Response.json({error:'Query too long'},{status:400});return cachedPublicJson(request,'faculty-keyword-options:'+query.toLowerCase(),()=>getFacultyKeywordOptions(query),600);}
