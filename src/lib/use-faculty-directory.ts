'use client';
import { useCallback, useEffect, useRef, useState } from 'react';
import type { Faculty, Filters } from './data';
import { decodeDirectory, type DirectoryWire } from './directory-wire';
import { peekPublicData, publicData } from './client-data-cache';
type Scope={mode:string;universityId:string|null;facultyId:string|null};
export function useFacultyDirectory(initial:Faculty[],nav:Scope,filters:Filters){
 const [faculty,setFaculty]=useState(initial);const known=useRef(initial);
 const [scope,setScope]=useState<{url:string;faculty:Faculty[]}|null>(null);
 const [scopeError,setScopeError]=useState<string|null>(null);const [attempt,setAttempt]=useState(0);
 const [cardError,setCardError]=useState(false);
 const merge=useCallback((incoming:Faculty[])=>{const map=new Map(known.current.map(f=>[f.id,f]));for(const f of incoming){const previous=map.get(f.id);map.set(f.id,previous?.keywords.length&&!f.keywords.length?{...f,keywords:previous.keywords}:f);}const next=[...map.values()];known.current=next;setFaculty(next);},[]);
 const loadCards=useCallback(async(ids:string[])=>{
  const missing=[...new Set(ids)].filter(id=>!known.current.some(f=>f.id===id)).sort();
  for(let i=0;i<missing.length;i+=40){const part=missing.slice(i,i+40);const result=await publicData<DirectoryWire>('/api/directory?ids='+part.join(','));merge(decodeDirectory(result));}
 },[merge]);
 const needsScope=!nav.facultyId&&(nav.mode==='keyword'||(nav.mode==='university'&&!!nav.universityId));
 const [query,setQuery]=useState(filters.query);
 useEffect(()=>{const timer=setTimeout(()=>setQuery(filters.query.trim()),200);return()=>clearTimeout(timer);},[filters.query]);
 const params=new URLSearchParams();if(nav.mode==='university'&&nav.universityId)params.set('university',nav.universityId);if(nav.mode==='keyword'){if(filters.query.trim()&&query)params.set('q',query);filters.keywords.slice().sort().forEach(id=>params.append('keyword',id));filters.ranks.slice().sort().forEach(id=>params.append('rank',id));filters.universityIds.slice().sort().forEach(id=>params.append('school',id));}
 const url=needsScope?'/api/directory'+(params.size?'?'+params:''):null;
 useEffect(()=>{
  if(!url)return;let active=true;setScopeError(null);
  const cached=peekPublicData<DirectoryWire>(url);if(cached){const items=decodeDirectory(cached);setScope({url,faculty:items});merge(items);return;}
  publicData<DirectoryWire>(url).then(data=>{if(active){const items=decodeDirectory(data);setScope({url,faculty:items});merge(items);}}).catch(()=>{if(active)setScopeError(url);});
  return()=>{active=false;};
 },[url,attempt,merge]);
 useEffect(()=>{
  setCardError(false);if(!nav.facultyId||known.current.some(f=>f.id===nav.facultyId))return;
  let active=true;const id=nav.facultyId;loadCards([id]).then(()=>{if(active&&!known.current.some(f=>f.id===id))setCardError(true);}).catch(()=>{if(active)setCardError(true);});
  return()=>{active=false;};
 },[nav.facultyId,loadCards,attempt]);
 return{faculty,scopeFaculty:url===scope?.url?scope.faculty:[],scopeLoading:!!url&&scope?.url!==url&&scopeError!==url,scopeError:!!url&&scopeError===url,cardError,loadCards,retry:()=>setAttempt(n=>n+1)};
}
