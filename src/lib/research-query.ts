import type { ResearchQuery } from './research-types';
export function researchQuery(request:Request):ResearchQuery{
 const p=new URL(request.url).searchParams;
 const keywords=[...new Set(p.getAll('keyword'))];
 const year=p.get('year')??'',month=p.get('month')??'',journal=p.get('journal')??'',query=(p.get('q')??'').trim(),page=p.get('page')??'1';
 if(keywords.length>30||keywords.some(k=>!/^https:\/\/openalex\.org\/keywords\/[a-z0-9-]{1,200}$/.test(k))||(year&&(!/^\d{4}$/.test(year)||Number(year)<1900||Number(year)>2100))||(month&&(!/^\d{1,2}$/.test(month)||Number(month)<1||Number(month)>12))||(journal&&!/^[a-z0-9-]{1,120}$/.test(journal))||query.length>200||!/^\d{1,6}$/.test(page)||Number(page)<1||Number(page)>100000)throw new Error('Invalid research filters');
 return{year:year?Number(year):null,month:month?Number(month):null,journal,query,keywords,page:Number(page)};
}
