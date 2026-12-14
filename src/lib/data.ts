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
export type FacultyProfile={total:number;bio:FacultyBio|null};
export type FacultyResearchPage={papers:Faculty['papers'];total:number;nextOffset:number|null};
export type DirectoryData={universities:University[];faculty:Faculty[]};
export const rankOptions=['Professor','Associate Professor','Assistant Professor'];
export type Filters={query:string;keywords:string[];ranks:string[];universityIds:string[]};
export const emptyFilters:Filters={query:'',keywords:[],ranks:[],universityIds:[]};
export type ChatMessage={id:string;role:'user'|'assistant';text:string;status?:'streaming'|'complete'|'error';papers?:{id:string;ref:string;title:string;url:string}[];facultyIds?:string[]};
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

 return{universityFor,filterFaculty};
}
