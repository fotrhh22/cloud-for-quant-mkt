import { getFacultyCards } from '@/lib/catalog';
import { universities } from '@/lib/universities';
import { rankOptions, type Filters } from '@/lib/data';
import { encodeDirectory } from '@/lib/directory-wire';
import { cachedPublicJson } from '@/lib/public-cache';
export const dynamic='force-dynamic';
export async function GET(request:Request){
 const params=new URL(request.url).searchParams;const university=params.get('university')??'';
 const raw=params.get('ids');const ids=raw?[...new Set(raw.split(','))].map(id=>id.toLowerCase()).sort():undefined;
 const filters:Filters={query:(params.get('q')??'').trim(),keywords:[...new Set(params.getAll('keyword'))].sort(),ranks:[...new Set(params.getAll('rank'))].sort(),universityIds:[...new Set(params.getAll('school'))].sort()};
 if((university&&!universities.some(u=>u.id===university))||(ids&&(ids.length>40||ids.some(id=>!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id))))||(university&&ids)||filters.query.length>200||filters.keywords.length>30||filters.keywords.some(k=>!/^https:\/\/openalex\.org\/keywords\/[a-z0-9-]{1,200}$/.test(k))||filters.ranks.some(r=>!rankOptions.includes(r))||filters.universityIds.some(id=>!universities.some(u=>u.id===id)))return Response.json({error:'Invalid directory scope'},{status:400});
 return cachedPublicJson(request,'directory:'+JSON.stringify([university,ids??null,filters]),async()=>encodeDirectory(await getFacultyCards({university:university||undefined,ids,keywords:!!university&&!ids,filters})),600);
}
