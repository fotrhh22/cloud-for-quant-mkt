'use client';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { ExternalLink, RotateCcw, Search, X } from 'lucide-react';
import { peekPublicData, publicData } from '@/lib/client-data-cache';
import { normalize, type University } from '@/lib/data';
import { labCategories, type LabsData } from '@/lib/labs-types';

export default function LabsBrowser({universities,renderFaculty,onFacultyNeeded}:{universities:University[];renderFaculty:(id:string)=>ReactNode;onFacultyNeeded:(ids:string[])=>Promise<void>}){
 const [data,setData]=useState<LabsData|undefined>(()=>peekPublicData('/api/labs'));
 const [error,setError]=useState(false),[attempt,setAttempt]=useState(0);
 const [university,setUniversity]=useState(''),[category,setCategory]=useState(''),[query,setQuery]=useState('');
 const [facultyLoading,setFacultyLoading]=useState(false),[facultyError,setFacultyError]=useState(false),[facultyAttempt,setFacultyAttempt]=useState(0);
 useEffect(()=>{let active=true;setError(false);publicData<LabsData>('/api/labs').then(v=>{if(active)setData(v);}).catch(()=>{if(active)setError(true);});return()=>{active=false;};},[attempt]);
 const universityById=useMemo(()=>new Map(universities.map(u=>[u.id,u])),[universities]);
 const options=universities.filter(u=>data?.items.some(o=>o.universityId===u.id));
 const items=useMemo(()=>{const words=normalize(query).split(/\s+/).filter(Boolean);return(data?.items??[]).filter(o=>{const u=universityById.get(o.universityId);const text=normalize(`${o.name} ${o.description} ${u?.name??''} ${u?.shortName??''}`);return(!university||o.universityId===university)&&(!category||o.category===category)&&words.every(word=>text.includes(word));});},[data,university,category,query,universityById]);
 const facultyKey=[...new Set(items.flatMap(o=>o.faculty.map(f=>f.id)))].sort().join(',');
 useEffect(()=>{let active=true;setFacultyError(false);if(!facultyKey){setFacultyLoading(false);return;}setFacultyLoading(true);onFacultyNeeded(facultyKey.split(',')).then(()=>{if(active)setFacultyLoading(false);}).catch(()=>{if(active){setFacultyLoading(false);setFacultyError(true);}});return()=>{active=false;};},[facultyKey,onFacultyNeeded,facultyAttempt]);
 function reset(){setUniversity('');setCategory('');setQuery('');}
 return <section className="labs-browser" aria-label="Labs & Centers">
  <div className="page-heading"><span className="eyebrow">RESEARCH ORGANIZATIONS</span><h1>Labs & Centers</h1><p>Explore marketing research labs, centers, and interdisciplinary groups.</p></div>
  <div className="labs-toolbar"><div className="search-field"><Search size={19}/><input type="search" aria-label="Search labs and centers" placeholder="Search organizations or research topics" value={query} onChange={e=>setQuery(e.target.value)}/>{query&&<button className="icon-button" aria-label="Clear lab search" onClick={()=>setQuery('')}><X size={16}/></button>}</div>
   <label>University<select aria-label="Lab university" value={university} onChange={e=>setUniversity(e.target.value)}><option value="">All universities</option>{options.map(u=><option key={u.id} value={u.id}>{u.shortName}</option>)}</select></label>
   <label>Category<select aria-label="Lab category" value={category} onChange={e=>setCategory(e.target.value)}><option value="">All categories</option>{labCategories.map(c=><option key={c.id} value={c.id}>{c.label}</option>)}</select></label></div>
  <div className="results-bar"><p role="status">{!data&&!error?'Loading labs and centers…':error?'Organizations unavailable':<><strong>{items.length}</strong> organizations</>}</p><button className="text-button" onClick={reset}><RotateCcw size={13}/>Reset filters</button></div>
  {error?<div className="empty-state"><h2>Couldn’t load labs and centers</h2><button className="secondary-button" onClick={()=>setAttempt(n=>n+1)}>Try again</button></div>:!data?<p className="library-loading" role="status">Loading organizations…</p>:!items.length?<div className="empty-state"><h2>No matching organizations</h2><p>Try another university, category, or research topic.</p><button className="secondary-button" onClick={reset}>Show all organizations</button></div>:<div className="labs-grid">{items.map(o=>{
   const u=universityById.get(o.universityId);return <article className="lab-card" key={o.id}>
    <div className="lab-category">{labCategories.find(c=>c.id===o.category)?.label}</div><h2>{o.name}</h2><p className="lab-university">{u?.shortName??o.universityId}{o.externalAffiliation?' · Faculty-affiliated external organization':''}</p><p className="lab-description">{o.description}</p><a className="lab-website" href={o.websiteUrl} target="_blank" rel="noreferrer">Official website<ExternalLink size={13}/></a>
    <div className="lab-faculty"><h3>Faculty in the directory</h3>{o.faculty.length?<div className="lab-faculty-grid" role="region" aria-label={`${o.name} faculty`} tabIndex={o.faculty.length>2?0:undefined}>{o.faculty.map(f=><div className="lab-faculty-item" key={f.id}><div className="lab-role">{f.roles.join(' · ')}</div>{renderFaculty(f.id)??<p className="muted" role="status">{facultyError?<button className="text-button" onClick={()=>setFacultyAttempt(n=>n+1)}>Retry loading faculty</button>:facultyLoading?'Loading faculty…':'Faculty profile unavailable'}</p>}</div>)}</div>:<p className="lab-no-faculty">No linked faculty in this directory</p>}</div>
   </article>;
  })}</div>}
 </section>;
}
