export type University = { id:string; name:string; school:string; shortName:string; color:string; source:string; logoUrl:string|null; logoDark:boolean };
export type AssetSource={url:string|null;evidence_file:string;method:string;checked_on:string};
export type FacultyAsset={url:string;status:string;download_verified:boolean;sources:AssetSource[];expires_at:string|null;note:string|null};
export type ResearchKeyword={id:string;name:string};
export type FacultyKeyword=ResearchKeyword & {count:number};
export type Faculty={
 id:string;name:string;universityId:string;rank:string;title:string;phd:string;
 photoUrl:string|null;websiteUrl:string|null;cvUrl:string|null;officialProfileUrl:string|null;
 keywords:FacultyKeyword[];about:string|null;summary:string|null;
 papers:{id:string;title:string;year:number|null;type:'Published';abstract:string|null;venue:string;url:string;keywords:ResearchKeyword[]}[];
 researchStatus:string;researchCount:number;
 assets:{photo:FacultyAsset|null;cv:FacultyAsset|null;personal_website:FacultyAsset|null};
 missingFields:string[];issues:string[];checkedOn:string;affiliationSource:{url:string|null;quote:string;checked_on:string};
};
export type FacultyBio={textEn:string;textKo:string;sources:{uri:string;title?:string}[];searchAttributionHtml:string|null};
export type FacultyProfile={papers:Faculty['papers'];bio:FacultyBio|null};
export type DirectoryData={universities:University[];faculty:Faculty[]};
export const rankOptions=['Professor','Associate Professor','Assistant Professor'];
export type Filters={query:string;keywords:string[];ranks:string[];universityIds:string[]};
export const emptyFilters:Filters={query:'',keywords:[],ranks:[],universityIds:[]};
export type ChatMessage={id:string;role:'user'|'assistant';text:string;facultyIds?:string[]};
export function normalize(value:string){return value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').normalize('NFC').toLowerCase().replace(/[-–]/g,' ').trim();}
export function createDirectoryTools(universities:University[],faculty:Faculty[]){
 const universityFor=(person:Faculty)=>universities.find(u=>u.id===person.universityId)!;
 const searchableText=new Map(faculty.map(f=>{const u=universityFor(f);return[f.id,normalize([f.name,f.rank,u.name,u.school,u.shortName,...f.keywords.map(k=>k.name)].join(' '))];}));
 const filterFaculty=(filters:Filters,universityId?:string)=>{
  const terms=normalize(filters.query).split(/\s+/).filter(Boolean);
  return faculty.filter(f=>{
   const text=searchableText.get(f.id)??'';
   return(!universityId||f.universityId===universityId)&&(!filters.universityIds.length||filters.universityIds.includes(f.universityId))&&(!filters.ranks.length||filters.ranks.includes(f.rank))&&(!filters.keywords.length||filters.keywords.some(id=>f.keywords.some(k=>k.id===id)))&&terms.every(t=>text.includes(t));
  });
 };
 const sampleAnswer=(question:string):Omit<ChatMessage,'id'>=>{
  const q=normalize(question);
  if(/how many|count/.test(q))return{role:'assistant',text:`The directory includes ${universities.length} universities and ${faculty.length} faculty. CV links are available for ${faculty.filter(f=>f.cvUrl).length} faculty, and personal websites for ${faculty.filter(f=>f.websiteUrl).length}.`};
  const matches=faculty.filter(f=>q.includes(normalize(f.name)));
  if(matches.length){const f=matches[0];return{role:'assistant',text:`${f.name} · ${universityFor(f).shortName}\n${f.rank}\n${f.cvUrl?'A CV link is available.':'No CV link has been collected.'} ${f.websiteUrl?'A personal website is available.':''}\nCollected publications: ${f.researchCount}.\nTop keywords: ${f.keywords.slice(0,5).map(k=>`${k.name} (${k.count} papers)`).join(', ')||'None'}.\nDirectory lookup is available. AI research explanations are not connected yet.`,facultyIds:matches.map(f=>f.id)};}
  const found=filterFaculty({...emptyFilters,query:question}).slice(0,5);
  if(found.length)return{role:'assistant',text:'Found matching faculty across the university directory.',facultyIds:found.map(f=>f.id)};
  return{role:'assistant',text:'Enter a faculty name or university. You can look up collected profiles and links. AI answers based on research content are not connected yet.'};
 };
 return{universityFor,filterFaculty,sampleAnswer};
}
