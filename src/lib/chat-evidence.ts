import {validDate,type ContextFaculty,type ContextPaper,type ResearchSearch} from './chat-context';

export const normalizeText=(value:string)=>value.normalize('NFKC').trim().replace(/\s+/g,' ');
const present=(value:unknown):value is string=>typeof value==='string' && !!value.trim();
function safeUrl(value:string){
  try{
    const u=new URL(value);
    return ['http:','https:'].includes(u.protocol)&&!u.username&&!u.password;
  }catch{return false;}
}

export function validFaculty(rows:ContextFaculty[]){
  return rows.filter(f=>present(f.id)&&present(f.name)&&present(f.university));
}

// Validate retrieved records independently of the ranking and of any benchmark labels.
export function checkPapers<T extends {papers:ContextPaper[];faculty:ContextFaculty[]}>(result:T,input:Partial<ResearchSearch>={}){
  const people=new Map(validFaculty(result.faculty).map(f=>[f.id,f]));
  const linked=new Set<string>(), seen=new Set<string>();
  const excluded:Record<string,number>={};
  function reject(reason:string){excluded[reason]=(excluded[reason]??0)+1;}
  const papers=[];
  for(const p of result.papers){
    if(!present(p.id)||!present(p.title)||!safeUrl(p.url)){reject('invalid_source');continue;}
    if(seen.has(p.id)){reject('duplicate');continue;}
    const date=p.publication_date??(p.year?`${p.year}-01-01`:'');
    if((date&&!validDate(date))||(input.from_date&&date<input.from_date)||(input.to_date&&(!date||date>input.to_date))){
      reject('date');continue;
    }
    if(input.journal&&!normalizeText(p.journal??'').toLowerCase().includes(normalizeText(input.journal).toLowerCase())){
      reject('journal');continue;
    }
    const faculty_ids=[...new Set(p.faculty_ids.filter(id=>people.has(id)))];
    if(input.faculty_ids?.length&&!faculty_ids.some(id=>input.faculty_ids!.includes(id))){
      reject('faculty');continue;
    }
    seen.add(p.id);
    faculty_ids.forEach(id=>linked.add(id));
    papers.push({...p,faculty_ids,evidence_level:present(p.abstract)?'abstract':'metadata'});
  }
  return {...result,papers,faculty:[...people.values()].filter(f=>linked.has(f.id)),
    evidence_status:papers.length?'usable':result.papers.length?'invalid':'empty',excluded};
}

// Require support for the lookup types actually requested before retrying a failed
// answer. A faculty lookup alone cannot rescue a failed publication lookup.
export function reusableEvidence(results:{toolName:string;output:unknown}[]){
  const required=new Set<string>(), supported=new Set<string>();
  for(const {toolName,output} of results){
    const group=toolName.endsWith('research')?'papers':toolName.endsWith('faculty')?'faculty':'stats';
    required.add(group);
    if(!output||typeof output!=='object'||'error' in output)continue;
    const row=output as Record<string,unknown>;
    if(group==='stats'){
      if(['universities','faculty','journal_papers'].every(k=>Number.isInteger(row[k])&&Number(row[k])>=0))supported.add(group);
    }else if(group==='papers'){
      if(row.evidence_status==='usable'&&Array.isArray(row.papers)&&row.papers.length)supported.add(group);
    }else if(Array.isArray(row.faculty)&&row.faculty.length)supported.add(group);
  }
  return required.size>0&&required.size===supported.size;
}
