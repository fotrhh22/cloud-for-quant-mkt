import type { Faculty, FacultyKeyword } from './data';
export type DirectoryWire={faculty:Faculty[];keywordOptions:{id:string;name:string}[];facultyKeywords:Record<string,[number,number][]>};
// Intern repeated keyword IDs/names; counts and exact OpenAlex IDs are preserved.
export function encodeDirectory(faculty:Faculty[]):DirectoryWire{
 const options:DirectoryWire['keywordOptions']=[],indices=new Map<string,number>(),links:DirectoryWire['facultyKeywords']={};
 const cards=faculty.map(f=>{links[f.id]=f.keywords.map(k=>{let i=indices.get(k.id);if(i===undefined){i=options.length;indices.set(k.id,i);options.push({id:k.id,name:k.name});}return[i,k.count];});return{...f,keywords:[]};});
 return{faculty:cards,keywordOptions:options,facultyKeywords:links};
}
export function decodeDirectory(wire:DirectoryWire):Faculty[]{return wire.faculty.map(f=>({...f,keywords:(wire.facultyKeywords[f.id]??[]).map(([i,count])=>({...wire.keywordOptions[i],count} as FacultyKeyword))}));}
