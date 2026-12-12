import { getResearchResults } from '@/lib/research';
export const dynamic='force-dynamic';
export async function GET(request:Request){
 const p=new URL(request.url).searchParams;
 const keywords=[...new Set(p.getAll('keyword'))];
 const year=p.get('year')??'',month=p.get('month')??'',journal=p.get('journal')??'',query=(p.get('q')??'').trim(),page=p.get('page')??'1';
 if(keywords.length>30||keywords.some(k=>!/^https:\/\/openalex\.org\/keywords\/[a-z0-9-]{1,200}$/.test(k))||(year&&(!/^\d{4}$/.test(year)||Number(year)<1900||Number(year)>2100))||(month&&(!/^\d{1,2}$/.test(month)||Number(month)<1||Number(month)>12))||(journal&&!/^[a-z0-9-]{1,120}$/.test(journal))||query.length>200||!/^\d{1,6}$/.test(page)||Number(page)<1||Number(page)>100000)return Response.json({error:'Invalid research filters'},{status:400});
 try{return Response.json(await getResearchResults({year:year?Number(year):null,month:month?Number(month):null,journal,query,keywords,page:Number(page)}),{headers:{'Cache-Control':'no-store'}});}
 catch{return Response.json({error:'Research library temporarily unavailable'},{status:503});}
}
