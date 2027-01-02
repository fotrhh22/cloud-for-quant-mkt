'use client';

import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { publicData, peekPublicData, preloadPublicData } from '@/lib/client-data-cache';
import { useFacultyDirectory } from '@/lib/use-faculty-directory';
import logoLayouts from '../../data/logo_layouts.json';
import dynamic from 'next/dynamic';
const ResearchBrowser=dynamic(()=>import('./research-browser'),{loading:()=> <p role="status">Loading research…</p>});
const ChatMarkdown=dynamic(()=>import('./chat-markdown'),{loading:()=> <p role="status">Loading answer…</p>});
import { chatConversation } from '@/lib/chat-history';
import { readSse, ChatConnectionError } from '@/lib/chat-events';
import { familyModel } from '@/lib/chat-model-families';
import AgentConnectionSettings,{defaultAgentConnection,type AgentConnection} from './agent-connection';
import { Search, X, ChevronDown, ChevronLeft, ChevronRight, MessageSquare, Send, ExternalLink, SlidersHorizontal, Sparkles, BookOpen, Check, RotateCcw } from 'lucide-react';
import { rankOptions, emptyFilters, normalize, createDirectoryTools, type Faculty, type Filters, type ChatMessage, type University, type DirectoryData, type FacultyBio, type FacultyProfile, type FacultyResearchPage } from '@/lib/data';

type Nav = { mode: 'university'|'keyword'|'research'|'agent'; universityId: string|null; facultyId: string|null };
const initialNav:Nav={mode:'university',universityId:null,facultyId:null};
const initialMessage:ChatMessage={id:'welcome',role:'assistant',text:'Describe your research interests, ask about a professor, or find related papers. Answers use the biographies and research collected across all universities.'};

type LogoLayout={viewBox:string;imageWidth:number;imageHeight:number;widthPercent:number;heightPercent:number;sha256:string};
function Logo({university,small=false}:{university:University;small?:boolean}) {
  const [failed,setFailed]=useState(false);
  const layout=(logoLayouts as Record<string,LogoLayout>)[university.id];
  const imageUrl=university.logoUrl?`${university.logoUrl}${university.logoUrl.includes('?')?'&':'?'}v=${layout?.sha256.slice(0,10)??'1'}`:null;
  return <span className={`university-logo real-logo ${small?'small':''}`} aria-hidden="true">{imageUrl&&!failed?(layout?
    <svg className="logo-artwork" viewBox={layout.viewBox} preserveAspectRatio="xMinYMid meet" style={{width:small?'100%':`${Math.min(layout.widthPercent,100)}%`,height:small?'100%':`${layout.heightPercent}%`}}>
      <image href={imageUrl} width={layout.imageWidth} height={layout.imageHeight} onError={()=>setFailed(true)}/>
    </svg>:<img src={imageUrl} alt="" onError={()=>setFailed(true)}/>):university.shortName.split(' ').map(w=>w[0]).slice(0,2).join('')}</span>;
}
function Portrait({person,size=86}:{person:Faculty;size?:number}) {
  const [failed,setFailed]=useState(false);
  if(person.photoUrl&&!failed)return <img src={person.photoUrl} alt={person.name} className="portrait real-portrait" style={{width:size,height:size}} loading="lazy" referrerPolicy="no-referrer" onError={()=>setFailed(true)}/>;
  return <span role="img" aria-label={`Photo unavailable for ${person.name}`} className="portrait portrait-placeholder" style={{width:size,height:size}}>{person.name.split(' ').map(w=>w[0]).slice(0,2).join('')}</span>;
}

function MultiSelect({label,options,values,onChange,searchable=false,onOpen,onSearch,loading=false,total,error=false,onRetry}:{label:string;options:{value:string;label:string}[];values:string[];onChange:(v:string[])=>void;searchable?:boolean;onOpen?:(open:boolean)=>void;onSearch?:(query:string)=>void;loading?:boolean;total?:number;error?:boolean;onRetry?:()=>void}) {
  const [query,setQuery]=useState('');
  const matching=searchable&&!onSearch?options.filter(o=>normalize(o.label).includes(normalize(query))):options;
  const visible=searchable?matching.slice(0,100):matching;
  return <details className="filter-dropdown" onToggle={e=>onOpen?.(e.currentTarget.open)}>
    <summary>{label}{values.length>0&&<span className="filter-count">{values.length}</span>}<ChevronDown size={15}/></summary>
    <div className="filter-options" role="group" aria-label={label}>
      {searchable&&<input className="keyword-filter-search" aria-label="Search keywords" placeholder="Search keywords…" value={query} onChange={e=>{setQuery(e.target.value);onSearch?.(e.target.value);}}/>}
      {error&&<button className="text-button" onClick={onRetry}>Couldn’t load keywords. Try again</button>}
      {loading&&<p role="status" className="keyword-options-note">Loading keywords…</p>}
      {!loading&&!error&&visible.map(o=><label key={o.value}><input type="checkbox" checked={values.includes(o.value)} onChange={()=>onChange(values.includes(o.value)?values.filter(v=>v!==o.value):[...values,o.value])}/><span>{o.label}</span></label>)}
      {searchable&&matching.length>100&&<p className="keyword-options-note">Showing 100 of {matching.length}. Type to narrow.</p>}
      {searchable&&!loading&&!error&&!matching.length&&<p className="keyword-options-note">No matching keywords.</p>}
      {onSearch&&total!==undefined&&total>100&&<p className="keyword-options-note">Showing 100 of {total}. Search to find more.</p>}
      {values.length>0&&<button className="text-button option-clear" onClick={()=>onChange([])}>Clear selection</button>}
    </div>
  </details>;
}

function workingUrl(id:string,page=1){return `/api/research/ssrn?faculty=${id}&page=${page}`;}
function preloadFaculty(id:string){preloadPublicData(workingUrl(id));preloadPublicData(`/api/faculty/${id}/profile`);preloadPublicData(`/api/faculty/${id}/research?offset=0`);}

function FacultyCard({person,university:u,global,onOpen}:{person:Faculty;university:University;global:boolean;onOpen:()=>void}) {
  return <button className="faculty-card" onPointerDown={()=>preloadFaculty(person.id)} onPointerEnter={()=>preloadFaculty(person.id)} onFocus={()=>preloadFaculty(person.id)} onClick={onOpen} aria-label={`View ${person.name}, ${u.shortName}`}>
    <Portrait person={person}/>
    <div className="faculty-card-copy"><h3>{person.name}</h3>
      {global&&<div className="card-university"><Logo university={u} small/>{u.shortName}</div>}
      <p className="card-rank">{person.rank}</p><p className="card-phd card-availability">{person.cvUrl?'CV available':'CV not collected'} · {person.websiteUrl?'Website available':'Website pending'}</p>
    </div><span className="card-open"><ExternalLink size={14}/></span>
  </button>;
}

function PaperKeywords({keywords,onKeyword}:{keywords:Faculty['papers'][number]['keywords'];onKeyword:(id:string)=>void}) {
  const [expanded,setExpanded]=useState(false);
  if(!keywords.length)return <div className="publication-keywords keyword-unavailable" aria-label="Publication keywords">Keywords unavailable</div>;
  return <div className="publication-keywords" aria-label="Publication keywords"><span className="paper-keyword-label">Keywords</span><div className="paper-keyword-items">{(expanded?keywords:keywords.slice(0,5)).map(k=><button className="paper-keyword" key={k.id} onClick={()=>onKeyword(k.id)}>{k.name}</button>)}{keywords.length>5&&<button className="paper-keyword-more" onClick={()=>setExpanded(!expanded)}>{expanded?'Show less':`+${keywords.length-5} more`}</button>}</div></div>;
}

function WorkingPapers({id,onKeyword}:{id:string;onKeyword:(id:string)=>void}) {
  const [data,setData]=useState<import('@/lib/research-types').ResearchResults|null>(()=>peekPublicData<import('@/lib/research-types').ResearchResults>(workingUrl(id))??null);
  const [retry,setRetry]=useState(0);
  const [error,setError]=useState(false);
  const [page,setPage]=useState(1);
  useEffect(()=>{
    let active=true;
    setError(false);
    publicData<import('@/lib/research-types').ResearchResults>(workingUrl(id,page))
      .then(next=>{if(active)setData(prev=>page===1||!prev?next:{...next,items:[...prev.items,...next.items]});})
      .catch(()=>{if(active)setError(true);});
    return ()=>{active=false;};
  },[id,page,retry]);
  if(!error&&data?.total===0)return null;
  return <section className="publication-section">
    <div className="research-header"><h3>Working Papers</h3><p className="muted research-count">SSRN{data&&` · ${data.total}`}</p></div>
    {!data&&!error&&<div className="working-placeholder" role="status">Loading working papers…</div>}
    {data&&<div className="publication-scroll working-scroll" role="region" aria-label="Working papers" tabIndex={0}>
      <ol className="publication-list">{data.items.map(paper=><li key={paper.id} className="publication-entry">
        <div className="publication-main"><a className="publication-title" href={paper.url} target="_blank" rel="noreferrer">{paper.title}<ExternalLink size={13}/></a><p className="publication-meta">SSRN · {paper.year}{paper.yearSource==='openalex'?' · OpenAlex year':''}</p></div>
        <PaperKeywords keywords={paper.keywords} onKeyword={onKeyword}/>
        {paper.abstract&&<details className="publication-abstract"><summary>Abstract</summary><p>{paper.abstract}</p></details>}
      </li>)}</ol>
      {data.total>data.items.length&&<button className="text-button" disabled={page!==data.page} onClick={()=>setPage(page+1)}>Load more papers</button>}
    </div>}
    {error&&<button className="text-button" onClick={()=>setRetry(n=>n+1)}>Retry loading working papers</button>}
  </section>;
}

function FacultyDetail({person,university:u,onClose,onKeyword}:{person:Faculty;university:University;onClose:()=>void;onKeyword:(id:string)=>void}) {
  const profileUrl=`/api/faculty/${person.id}/profile`,researchUrl=`/api/faculty/${person.id}/research?offset=0`;
  const cachedProfile=peekPublicData<FacultyProfile>(profileUrl),cachedResearch=peekPublicData<FacultyResearchPage>(researchUrl);
  const [papers,setPapers]=useState<Faculty['papers']>(cachedResearch?.papers??[]);
  const [bio,setBio]=useState<FacultyBio|null>(cachedProfile?.bio??null);
  const [bioLoading,setBioLoading]=useState(!cachedProfile),[bioError,setBioError]=useState(false);
  const [researchLoading,setResearchLoading]=useState(!cachedResearch);
  const [researchError,setResearchError]=useState(false);const [researchAttempt,setResearchAttempt]=useState(0);
  const [nextOffset,setNextOffset]=useState<number|null>(cachedResearch?.nextOffset??null),[total,setTotal]=useState(cachedResearch?.total??person.researchCount);
  const [loadingMore,setLoadingMore]=useState(false),[moreError,setMoreError]=useState(false);
  const generation=useRef(person.id);
  useEffect(()=>{
    let active=true;generation.current=person.id;setBioError(false);setResearchError(false);setBioLoading(!peekPublicData(profileUrl));setResearchLoading(!peekPublicData(researchUrl));
    publicData<FacultyProfile>(profileUrl).then(data=>{if(active){setBio(data.bio);setBioLoading(false);}}).catch(()=>{if(active){setBioError(true);setBioLoading(false);}});
    publicData<FacultyResearchPage>(researchUrl).then(data=>{if(active){setPapers(data.papers);setTotal(data.total);setNextOffset(data.nextOffset);setResearchLoading(false);}}).catch(()=>{if(active){setResearchError(true);setResearchLoading(false);}});
    return()=>{active=false;generation.current='';};
  },[profileUrl,researchUrl,person.id,researchAttempt]);
  async function loadMore(){
    if(nextOffset===null||loadingMore)return;const id=person.id;setLoadingMore(true);setMoreError(false);
    try{const data=await publicData<FacultyResearchPage>(`/api/faculty/${id}/research?offset=${nextOffset}`);if(generation.current!==id)return;setPapers(current=>[...current,...data.papers.filter(p=>!current.some(c=>c.id===p.id))]);setNextOffset(data.nextOffset);setTotal(data.total);}
    catch{if(generation.current===id)setMoreError(true);}finally{if(generation.current===id)setLoadingMore(false);}
  }
  return <article className="faculty-page" aria-labelledby="profile-title">
    <div className="profile-shell"><div className="profile-toolbar"><button className="breadcrumb profile-back" onClick={onClose}><ChevronLeft size={17}/>Back to results</button><span>FACULTY PROFILE</span></div>
      <div className="profile-body"><div className="profile-heading"><Portrait person={person} size={124}/><div><h1 id="profile-title">{person.name}</h1><div className="profile-school"><Logo university={u} small/><span className="profile-school-name">{u.name} · {u.school}</span></div><p>{person.rank}</p>
        <div className="profile-links">
          {person.officialProfileUrl&&<a href={person.officialProfileUrl} target="_blank" rel="noreferrer">Official profile <ExternalLink size={13}/></a>}
          {person.websiteUrl?<a href={person.websiteUrl} target="_blank" rel="noreferrer">Personal website <ExternalLink size={13}/></a>:<span>Website <span className="unavailable">Not collected</span></span>}
          {person.cvUrl?<a href={person.cvUrl} target="_blank" rel="noreferrer">CV <ExternalLink size={13}/></a>:<span>CV <span className="unavailable">Not collected</span></span>}
        </div></div></div>
        {bioLoading?<section className="bio-section" aria-busy="true"><h2>About</h2><p className="muted" role="status">Loading biography…</p></section>:bioError?<section className="bio-section"><h2>About</h2><p className="muted">Couldn’t load biography. <button className="text-button" onClick={()=>setResearchAttempt(n=>n+1)}>Try again</button></p></section>:bio&&<section className="bio-section" aria-labelledby="bio-heading"><div className="bio-header"><div><h2 id="bio-heading">About</h2><span className="bio-attribution">AI-generated</span></div></div><p className="bio-text" lang="en">{bio.textEn}</p></section>}
        <WorkingPapers id={person.id} onKeyword={onKeyword}/>
        <section className="publication-section" aria-labelledby="research-heading"><div className="research-header"><h3 id="research-heading">Published Research</h3><p className="muted research-count">Publications · {total}</p></div>
          {researchLoading?<p className="muted" role="status">Loading published research…</p>:researchError?<p className="muted">Couldn’t load research. <button className="text-button" onClick={()=>setResearchAttempt(n=>n+1)}>Try again</button></p>:papers.length?<><div className={`publication-scroll ${total>5?'many-publications':''}`} role="region" aria-label="Published research list" tabIndex={0}><ol className="publication-list">{papers.map(paper=><li key={paper.id} className="publication-entry"><div className="publication-main"><a className="publication-title" href={paper.url} target="_blank" rel="noreferrer">{paper.title}<ExternalLink size={13}/></a><p className="publication-meta">{paper.venue}{paper.year?` · ${paper.year}`:''}</p></div><PaperKeywords keywords={paper.keywords} onKeyword={onKeyword}/>{paper.abstract&&<details className="publication-abstract"><summary>Abstract</summary><p>{paper.abstract}</p></details>}</li>)}</ol>{nextOffset!==null&&<div className="research-load-more"><button className="text-button" disabled={loadingMore} onClick={loadMore}>{loadingMore?'Loading…':moreError?'Try loading more research again':'Load more research'}</button><span className="muted">{papers.length} of {total}</span></div>}</div></>:<p className="muted">{['needs_author_review','shared_author_id_needs_review'].includes(person.researchStatus)?'Research author verification is pending.':person.researchStatus==='api_error'||person.researchStatus==='incomplete_paging'?'Research collection is incomplete.':person.researchStatus==='author_not_found'?'No researcher ID has been confirmed.':person.researchStatus==='not_collected'?'Published research is not available yet.':'No published research was found in the selected venues.'}</p>}
        </section>
      </div>
    </div>
  </article>;
}

export default function Explorer({universities,faculty:initialFaculty,initialFacultyId=null,initialMode='university'}:DirectoryData&{initialFacultyId?:string|null;initialMode?:Nav['mode']}) {
  const [ssrn,setSsrn]=useState(false);
  const [nav,setNav]=useState<Nav>({...initialNav,mode:initialMode,facultyId:initialFacultyId});
  const [historyCursor,setHistoryCursor]=useState(0);const historyLimit=useRef(0);
  const [universityQuery,setUniversityQuery]=useState('');
  const [universityFilters,setUniversityFilters]=useState<Filters>(emptyFilters);
  const [globalFilters,setGlobalFilters]=useState<Filters>(emptyFilters);
  const {faculty,scopeFaculty,scopeLoading,scopeError,cardError,loadCards,retry:retryDirectory}=useFacultyDirectory(initialFaculty,nav,globalFilters);
  const {universityFor}=useMemo(()=>createDirectoryTools(universities,faculty),[universities,faculty]);
  const {filterFaculty}=useMemo(()=>createDirectoryTools(universities,scopeFaculty),[universities,scopeFaculty]);
  const [messages,setMessages]=useState<ChatMessage[]>([initialMessage]);
  const [connection,setConnection]=useState<AgentConnection>(defaultAgentConnection);
  const [defaultAvailable,setDefaultAvailable]=useState<boolean|null>(null);const [defaultModel,setDefaultModel]=useState(defaultAgentConnection.model);
  const [chatInput,setChatInput]=useState(''); const [pending,setPending]=useState(false);const [chatStatus,setChatStatus]=useState('');
  const [mobileFilters,setMobileFilters]=useState(false); const [ready,setReady]=useState(false);
  const chatRequest=useRef<AbortController|null>(null); const chatField=useRef<HTMLTextAreaElement>(null);
  const chatViewport=useRef<HTMLDivElement>(null),chatContent=useRef<HTMLDivElement>(null),chatSpacer=useRef<HTMLDivElement>(null);
  const latestQuestion=messages.filter(m=>m.role==='user').at(-1);
  const latestQuestionId=latestQuestion?.id;

  useEffect(()=>{
    function readLocation(){
      const p=new URLSearchParams(location.search);const pathId=location.pathname.match(/^\/faculty\/([^/]+)\/?$/)?.[1];
      const person=faculty.find(f=>f.id===(pathId??p.get('faculty')));
      const mode=location.pathname==='/agent'||p.get('mode')==='agent'?'agent':location.pathname==='/research'||p.get('mode')==='research'?'research':p.get('mode')==='keyword'?'keyword':'university';
      setGlobalFilters(emptyFilters);setUniversityFilters(emptyFilters);setUniversityQuery('');setMobileFilters(false);setKeywordOpen(false);setKeywordQuery('');setKeywordSearch('');
      setNav({mode,universityId:universities.some(u=>u.id===p.get('university'))?p.get('university'):person?.universityId??null,facultyId:pathId??p.get('faculty')??null});
      const index=history.state?.qmIndex??0;setHistoryCursor(index);historyLimit.current=Math.max(historyLimit.current,index);
    }
    if(history.state?.qmIndex===undefined)history.replaceState({...history.state,qmIndex:0},'');
    const oldRestoration=history.scrollRestoration;history.scrollRestoration='manual';
    readLocation();setReady(true);window.addEventListener('popstate',readLocation);
    return()=>{history.scrollRestoration=oldRestoration;window.removeEventListener('popstate',readLocation);chatRequest.current?.abort();};
  },[]);
  useEffect(()=>{
    function closeOtherMenus(event:PointerEvent){document.querySelectorAll<HTMLDetailsElement>('.filter-dropdown[open]').forEach(el=>{if(!el.contains(event.target as Node))el.open=false;});}
    document.addEventListener('pointerdown',closeOtherMenus);return()=>document.removeEventListener('pointerdown',closeOtherMenus);
  },[]);
  useEffect(()=>{if(nav.mode!=='agent')return;const controller=new AbortController();fetch('/api/chat',{signal:controller.signal}).then(r=>r.ok?r.json():Promise.reject()).then(data=>{setDefaultAvailable(data.defaultAvailable);setDefaultModel(data.defaultModel);}).catch(()=>{});return()=>controller.abort();},[nav.mode]);
  useEffect(()=>{if(nav.mode==='agent'&&!nav.facultyId&&window.matchMedia('(min-width: 641px)').matches)chatField.current?.focus({preventScroll:true});},[nav.mode,nav.facultyId]);
  useEffect(()=>{
    const field=chatField.current;if(!field)return;
    field.style.height='0px';
    const limit=Math.max(48,Math.min(112,window.innerHeight*.18));
    const contentHeight=chatInput?field.scrollHeight:34;
    field.style.height=`${Math.max(34,Math.min(contentHeight,limit))}px`;
    field.style.overflowY=contentHeight>limit?'auto':'hidden';
  },[chatInput,nav.mode,nav.facultyId]);
  useEffect(()=>{if(ready)window.scrollTo({top:0,left:0,behavior:'instant'});},[nav.mode,nav.universityId,nav.facultyId,ready]);
  useEffect(()=>{
    if(nav.mode!=='agent'||nav.facultyId)return;
    if(!latestQuestionId){chatViewport.current?.scrollTo({top:0,behavior:'auto'});return;}
    const viewport=chatViewport.current,content=chatContent.current,spacer=chatSpacer.current;
    const question=viewport?.querySelector<HTMLElement>('[data-latest-question="true"]');
    if(!viewport||!content||!spacer||!question)return;
    // Reserve only the space needed to align a short new turn at the top.
    // Shrink this space as the response grows, without scrolling on each token.
    function sizeSpace(){
      const style=getComputedStyle(viewport!);
      const available=viewport!.clientHeight-parseFloat(style.paddingTop)-parseFloat(style.paddingBottom);
      const turnHeight=content!.getBoundingClientRect().bottom-question!.getBoundingClientRect().top;
      spacer!.style.height=`${Math.max(0,available-turnHeight)}px`;
    }
    sizeSpace();
    const observer=new ResizeObserver(sizeSpace);observer.observe(viewport);observer.observe(content);
    const frame=requestAnimationFrame(()=>{
      sizeSpace();
      const top=viewport.scrollTop+question.getBoundingClientRect().top-viewport.getBoundingClientRect().top-viewport.clientTop-parseFloat(getComputedStyle(viewport).paddingTop);
      viewport.scrollTo({top:Math.max(0,top),behavior:window.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});
    });
    return()=>{cancelAnimationFrame(frame);observer.disconnect();};
  },[latestQuestionId,nav.mode,nav.facultyId]);


  function viewUrl(next:Nav){
    const params=new URLSearchParams();if(next.mode==='keyword')params.set('mode','keyword');if((next.mode==='research'||next.mode==='agent')&&next.facultyId)params.set('mode',next.mode);if(next.universityId&&(next.mode==='university'||next.mode==='keyword'))params.set('university',next.universityId);
    return `${next.facultyId?`/faculty/${next.facultyId}`:next.mode==='research'?'/research':next.mode==='agent'?'/agent':'/'}${params.size?`?${params}`:''}`;
  }
  function navigate(next:Nav,filtersOverride?:Filters){
    setKeywordOpen(false);setKeywordQuery('');setKeywordSearch('');
    setGlobalFilters(next.mode==='keyword'&&filtersOverride?filtersOverride:emptyFilters);
    setUniversityFilters(next.mode==='university'&&filtersOverride?filtersOverride:emptyFilters);setUniversityQuery('');
    document.querySelectorAll<HTMLDetailsElement>('.filter-dropdown[open]').forEach(el=>{el.open=false;});
    const index=(history.state?.qmIndex??0)+1;historyLimit.current=index;setHistoryCursor(index);
    history.pushState({...history.state,qmIndex:index},'',viewUrl(next));setNav(next);setMobileFilters(false);
  }
  useEffect(()=>{
    if(!ready)return;
    const url=viewUrl(nav);
    if(`${location.pathname}${location.search}`!==url)history.replaceState({...history.state},'',url);
  },[ready,nav]);
  function backToResults(){if((history.state?.qmIndex??0)>0)history.back();else navigate({...nav,facultyId:null});}
  const selectedUniversity=universities.find(u=>u.id===nav.universityId);
  const selectedFaculty=faculty.find(f=>f.id===nav.facultyId);
  const keywordOptions=useMemo(()=>Array.from(new Map(scopeFaculty.flatMap(f=>f.keywords.map(k=>[k.id,{value:k.id,label:k.name}] as const))).values()).sort((a,b)=>a.label.localeCompare(b.label)),[scopeFaculty]);
  const [keywordOpen,setKeywordOpen]=useState(false),[keywordQuery,setKeywordQuery]=useState(''),[keywordSearch,setKeywordSearch]=useState('');
  const [globalKeywordError,setGlobalKeywordError]=useState(false),[globalKeywordRetry,setGlobalKeywordRetry]=useState(0);
  const [globalOptions,setGlobalOptions]=useState<{value:string;label:string}[]>([]),[keywordTotal,setKeywordTotal]=useState(0),[keywordsLoading,setKeywordsLoading]=useState(false);
  useEffect(()=>{const timer=setTimeout(()=>setKeywordSearch(keywordQuery.trim()),200);return()=>clearTimeout(timer);},[keywordQuery]);
  useEffect(()=>{if(!keywordOpen||nav.mode!=='keyword')return;let active=true;setKeywordsLoading(true);setGlobalKeywordError(false);publicData<{options:{value:string;label:string}[];total:number}>('/api/directory/keywords'+(keywordSearch?'?q='+encodeURIComponent(keywordSearch):'')).then(data=>{if(active){setGlobalOptions(data.options);setKeywordTotal(data.total);setKeywordsLoading(false);}}).catch(()=>{if(active){setGlobalOptions([]);setGlobalKeywordError(true);setKeywordsLoading(false);}});return()=>{active=false;};},[keywordOpen,keywordSearch,nav.mode,globalKeywordRetry]);
  const keywordNames=new Map([...keywordOptions,...globalOptions].map(k=>[k.value,k.label]));
  const currentFilters=nav.mode==='keyword'?globalFilters:universityFilters;
  const setFilters=nav.mode==='keyword'?setGlobalFilters:setUniversityFilters;
  const isUniversityHome=nav.mode==='university'&&!selectedUniversity;
  const results=nav.mode==='keyword'?scopeFaculty:filterFaculty(currentFilters,nav.mode==='university'?nav.universityId??undefined:undefined);
  const visibleUniversities=universities.filter(u=>normalize(`${u.name} ${u.school} ${u.shortName}`).includes(normalize(universityQuery)));
  const filterCount=currentFilters.keywords.length+currentFilters.ranks.length+currentFilters.universityIds.length;
  useEffect(()=>{const ids=messages.flatMap(m=>m.facultyIds??[]);if(ids.length)void loadCards(ids).catch(()=>{});},[messages,loadCards]);
  function openFaculty(id:string){navigate({...nav,facultyId:id});}
  function selectKeyword(keyword:string){navigate({...nav,mode:'keyword',facultyId:null},{...emptyFilters,keywords:[keyword]});}
  async function submitQuestion(question:string,retry=false){
    const text=question.trim();if(!text||pending||chatRequest.current)return;
    const previous=retry&&latestQuestion?messages.slice(0,messages.indexOf(latestQuestion)):messages;
    const next=[...previous,{id:crypto.randomUUID(),role:'user' as const,text}];
    setMessages(next);if(!retry)setChatInput('');setPending(true);setChatStatus('Understanding your question…');
    const controller=new AbortController();chatRequest.current=controller;const answerId=crypto.randomUUID();
    const requestStarted=performance.now();let serverRequestId:string|null=null;
    try{
      const response=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},signal:controller.signal,body:JSON.stringify({mode:connection.mode,...(connection.mode==='custom'?{provider:connection.provider,model:connection.availableModels?.find(model=>familyModel(model.name)===connection.model)?.id??connection.model,apiKey:connection.apiKey}:{}),messages:chatConversation(next)})}).catch(()=>{throw new ChatConnectionError('Could not connect to the research assistant. Please try again.');});
      serverRequestId=response.headers.get('X-Chat-Request-ID');
      if(!response.ok){const data=await response.json();throw new Error(data.error||'Could not get an answer. Please try again.');}
      if(controller.signal.aborted)return;
      if(!response.headers.get('Content-Type')?.includes('text/event-stream')){
       const data=await response.json();if(controller.signal.aborted)return;
       setMessages(m=>[...m,{id:crypto.randomUUID(),role:'assistant',text:data.text,facultyIds:data.facultyIds,papers:data.papers}]);
      }else{
       if(!response.body)throw new Error('The answer stream was empty. Please retry.');
       let created=false,finished=false,streamedText='',paintedAt=0;
       for await(const frame of readSse(response.body)){
        if(controller.signal.aborted)return;
        const event=JSON.parse(frame);
        if(event.type==='error')throw new Error(event.error||'The answer was interrupted. Please retry.');
        if(event.type==='status'){setChatStatus(event.text);continue;}
        if(event.type==='reset'){streamedText='';created=false;setMessages(m=>m.filter(item=>item.id!==answerId));continue;}
        if(event.type==='text'||event.type==='done'){
         streamedText=event.type==='done'?event.text:streamedText+(event.delta??'');
         const now=performance.now();if(event.type==='text'&&created&&now-paintedAt<50)continue;paintedAt=now;
         const message:ChatMessage={id:answerId,role:'assistant',text:streamedText,status:event.type==='done'?'complete':'streaming',...(event.type==='done'?{facultyIds:event.facultyIds,papers:event.papers}:{})};
         if(!created){created=true;setMessages(m=>[...m,message]);}else setMessages(m=>m.map(item=>item.id===answerId?message:item));
         setChatStatus('');if(event.type==='done')finished=true;
        }
       }
       if(!finished)throw new ChatConnectionError('The connection closed before the answer finished. Please try again.');
      }
    }catch(error){if(!controller.signal.aborted)setMessages(m=>[...m.map(item=>item.id===answerId?{...item,status:'error' as const}:item),{id:crypto.randomUUID(),role:'assistant',status:'error',text:error instanceof ChatConnectionError?`${error.message} (Connection, ${Math.round((performance.now()-requestStarted)/1000)}s${serverRequestId?`; reference ${serverRequestId.slice(0,8)}`:''})`:error instanceof Error?error.message:'Could not connect. Please try again.'}]);}
    finally{if(chatRequest.current===controller){chatRequest.current=null;setPending(false);}}
  }
  function onChatSubmit(event:FormEvent){event.preventDefault();submitQuestion(chatInput);}

  const agentView = <section className="agent-page" aria-label="Research Copilot"><div className="chat-header"><div><span className="agent-icon"><Sparkles size={19}/></span><h1>Research Copilot</h1><p>Explore faculty across all universities.</p></div><span className="agent-preview">{connection.mode==='default'?'Gemini':'Your API key'}</span></div>
        <div ref={chatViewport} className="chat-messages" role="log" aria-label="Conversation" aria-live="polite"><div ref={chatContent} className="chat-content">{messages.map(m=><div key={m.id} className={`chat-message ${m.role}`} data-latest-question={m.id===latestQuestionId?'true':undefined}><span className="message-label">{m.role==='assistant'?'Research Copilot':'You'}</span>{m.role==='assistant'?<ChatMarkdown text={m.text}/>:<p>{m.text}</p>}{m.status==='error'&&m===messages.at(-1)&&latestQuestion&&!pending&&<button className="text-button" onClick={()=>submitQuestion(latestQuestion.text,true)}>Retry</button>}{m.facultyIds?.map(id=>{const f=faculty.find(f=>f.id===id);if(!f)return null;return <div className="chat-result" key={id}><button onClick={()=>openFaculty(id)}><strong>{f.name}</strong><span>{universityFor(f).shortName}</span><span className="chat-view">View faculty <ExternalLink size={12}/></span></button><a href={universityFor(f).source} target="_blank" rel="noreferrer">University directory <ExternalLink size={12}/></a></div>;})}{m.papers&&m.papers.length>0&&<div className="chat-paper-sources">{m.papers.map(p=><a key={p.id} href={p.url} target="_blank" rel="noreferrer">[{p.ref}] {p.title}<ExternalLink size={12}/></a>)}</div>}</div>)}{messages.length===1&&<div className="chat-suggestions"><span>TRY A QUESTION</span>{['Find faculty studying digital advertising','Anna Tuchman’s recent research','How many faculty are listed?'].map(q=><button key={q} onClick={()=>submitQuestion(q)}>{q}<MessageSquare size={14}/></button>)}</div>}{pending&&chatStatus&&<div className="chat-thinking" role="status"><span/><span/><span/>{chatStatus}</div>}</div>{latestQuestionId&&<div ref={chatSpacer} className="chat-scroll-space" aria-hidden="true"/>}</div>
        <div className="chat-compose"><p><BookOpen size={12}/>Answers use collected Bio, papers, abstracts, and keywords</p><form onSubmit={onChatSubmit}><textarea ref={chatField} aria-label="Ask about faculty or research" rows={1} placeholder="Ask a question…" maxLength={6000} value={chatInput} onChange={e=>setChatInput(e.target.value)} onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();submitQuestion(chatInput);}}}/><div className="chat-compose-actions"><AgentConnectionSettings value={connection} onChange={setConnection} defaultAvailable={defaultAvailable} defaultModel={defaultModel} disabled={pending}/><button type="submit" aria-label="Send question" disabled={!chatInput.trim()||pending||(connection.mode==='custom'&&(!connection.apiKey.trim()||!connection.model.trim()))}><Send size={18}/></button></div></form><div className="chat-bottom"><span>Enter to send · Shift + Enter for a new line</span>{messages.length>1&&<button onClick={()=>{chatRequest.current?.abort();chatRequest.current=null;setPending(false);setMessages([initialMessage]);}}>Clear chat</button>}</div></div>
      </section>;

  return <>
    <header className="site-header"><div className="header-inner"><button className="brand" onClick={()=>navigate(initialNav,emptyFilters)} aria-label="Quant Marketing Cloud home"><span className="brand-name">Quant Marketing</span><span className="brand-cloud">Cloud</span></button><div className="history-controls" aria-label="Page navigation"><button className="icon-button" aria-label="Go back" title="Go back" disabled={historyCursor===0} onClick={()=>history.back()}><ChevronLeft size={18}/></button><button className="icon-button" aria-label="Go forward" title="Go forward" disabled={historyCursor>=historyLimit.current} onClick={()=>history.forward()}><ChevronRight size={18}/></button></div><nav className="mode-switch" aria-label="Main navigation"><button className={(nav.mode==='university'||nav.mode==='keyword')||selectedFaculty?'active':''} aria-pressed={(nav.mode==='university'||nav.mode==='keyword')||!!selectedFaculty} onClick={()=>navigate(initialNav)}>Faculty</button><button className={nav.mode==='research'&&!selectedFaculty?'active':''} aria-pressed={nav.mode==='research'&&!selectedFaculty} onPointerEnter={()=>preloadPublicData('/api/research/options')} onFocus={()=>preloadPublicData('/api/research/options')} onClick={()=>navigate({mode:'research',universityId:null,facultyId:null})}>Research</button><button className={nav.mode==='agent'&&!selectedFaculty?'active':''} aria-pressed={nav.mode==='agent'&&!selectedFaculty} onClick={()=>navigate({mode:'agent',universityId:null,facultyId:null})}>Research Copilot</button></nav></div></header>
    <div className="app-layout">
      <main id="main-content" className="main-content">
        {(nav.mode==='university'||nav.mode==='keyword')&&!nav.facultyId&&<nav className="faculty-browse-tabs" aria-label="Faculty browsing"><button aria-pressed={nav.mode==='university'} onClick={()=>navigate({...initialNav,mode:'university'})} aria-label="By University"><span className="desktop-browse-label">By </span>University</button><button aria-pressed={nav.mode==='keyword'} onClick={()=>navigate({...initialNav,mode:'keyword'})} aria-label="By Name / Keyword"><span className="desktop-browse-label">By </span>Name / Keyword</button></nav>}
        {nav.mode==='research'&&!nav.facultyId&&<nav className="faculty-browse-tabs" aria-label="Research library">
          <button aria-pressed={!ssrn} onClick={()=>setSsrn(false)}>Journals</button>
          <button aria-pressed={ssrn} onClick={()=>setSsrn(true)}>SSRN</button>
        </nav>}
        {nav.facultyId&&!selectedFaculty?<div className="empty-state"><h2>{cardError?'Couldn’t load faculty':'Loading faculty profile…'}</h2>{cardError&&<button className="secondary-button" onClick={retryDirectory}>Try again</button>}</div>:selectedFaculty?<FacultyDetail key={selectedFaculty.id} person={selectedFaculty} university={universityFor(selectedFaculty)} onClose={backToResults} onKeyword={selectKeyword}/>:nav.mode==='agent'?agentView:nav.mode==='research'?<ResearchBrowser ssrn={ssrn} key={historyCursor+String(ssrn)} onFacultyNeeded={loadCards} renderFaculty={id=>{const person=faculty.find(f=>f.id===id);return person?<FacultyCard person={person} university={universityFor(person)} global onOpen={()=>openFaculty(id)}/>:null;}}/>:isUniversityHome?<>
          <div className="page-heading"><span className="eyebrow">THE RESEARCH DIRECTORY</span><h1>Explore Universities</h1><p>Discover quantitative marketing faculty, one university at a time.</p></div>
          <div className="university-search-row"><div className="search-field"><Search size={19}/><input aria-label="Search university" placeholder="Search university or business school" value={universityQuery} onChange={e=>setUniversityQuery(e.target.value)}/>{universityQuery&&<button className="icon-button" aria-label="Clear university search" onClick={()=>setUniversityQuery('')}><X size={16}/></button>}</div><span className="scope-label">{visibleUniversities.length} universities</span></div>
          {visibleUniversities.length?<div className="university-grid">{visibleUniversities.map(u=><button className="university-card" key={u.id} onPointerEnter={()=>preloadPublicData(`/api/directory?university=${u.id}`)} onFocus={()=>preloadPublicData(`/api/directory?university=${u.id}`)} aria-label={`Explore ${u.name}`} onClick={()=>{setUniversityFilters(emptyFilters);navigate({...nav,universityId:u.id},emptyFilters);}}><Logo university={u}/><div><h2>{u.name}</h2><p>{u.shortName}</p></div><ChevronLeft className="university-enter" size={17}/></button>)}</div>:<Empty title="No universities found" text="Try a university name or business school, such as Booth or Stanford." onReset={()=>setUniversityQuery('')}/>}
        </>:<>
          {nav.mode==='university'&&selectedUniversity?<><button className="breadcrumb" onClick={()=>navigate({...nav,universityId:null})}><ChevronLeft size={16}/>Universities<span>/</span><strong>{selectedUniversity.shortName}</strong></button><div className="university-heading"><Logo university={selectedUniversity}/><div><span className="eyebrow">UNIVERSITY DIRECTORY</span><h1>{selectedUniversity.name}</h1><p>{selectedUniversity.school}{!selectedUniversity.school.toLowerCase().includes('school')?' School of Business':''}</p></div></div></>:<div className="page-heading"><span className="eyebrow">ACROSS ALL UNIVERSITIES</span><h1>Search Faculty</h1><p>Find faculty by name, university, or rank.</p></div>}
          <div className="search-toolbar"><div className="search-field"><Search size={20}/><input aria-label="Search faculty" placeholder={nav.mode==='keyword'?'Search by faculty name, university, or keyword':'Search faculty within this university'} value={currentFilters.query} onChange={e=>setFilters({...currentFilters,query:e.target.value})}/>{currentFilters.query&&<button className="icon-button" aria-label="Clear faculty search" onClick={()=>setFilters({...currentFilters,query:''})}><X size={16}/></button>}</div><button className="mobile-filter-button" onClick={()=>setMobileFilters(!mobileFilters)} aria-expanded={mobileFilters}><SlidersHorizontal size={17}/>Filters {filterCount||''}</button></div>
          <div className={`filters-row ${mobileFilters?'mobile-open':''}`}>
            <MultiSelect key={`keywords:${nav.mode}:${nav.universityId??''}`} label="Keywords" searchable onOpen={setKeywordOpen} error={nav.mode==='keyword'&&globalKeywordError} onRetry={()=>setGlobalKeywordRetry(n=>n+1)} onSearch={nav.mode==='keyword'?setKeywordQuery:undefined} loading={nav.mode==='keyword'&&keywordsLoading} total={nav.mode==='keyword'?keywordTotal:undefined} options={nav.mode==='keyword'?globalOptions:keywordOptions} values={currentFilters.keywords} onChange={v=>setFilters({...currentFilters,keywords:v})}/>

            {nav.mode==='keyword'&&<MultiSelect label="University" options={universities.map(u=>({value:u.id,label:u.shortName}))} values={currentFilters.universityIds} onChange={v=>setFilters({...currentFilters,universityIds:v})}/>}
            <MultiSelect label="Rank" options={rankOptions.map(v=>({value:v,label:v}))} values={currentFilters.ranks} onChange={v=>setFilters({...currentFilters,ranks:v})}/>
          </div>
          {filterCount>0&&<div className="active-filters">{(['keywords','universityIds','ranks'] as const).flatMap(kind=>currentFilters[kind].map(value=><button key={`${kind}-${value}`} onClick={()=>setFilters({...currentFilters,[kind]:currentFilters[kind].filter(v=>v!==value)})} aria-label={`Remove ${value} filter`}>{kind==='universityIds'?universities.find(u=>u.id===value)?.shortName:kind==='keywords'?keywordNames.get(value)??value.split('/').pop()?.replaceAll('-',' '):value}<X size={13}/></button>))}<span>OR within a filter · AND across filters</span></div>}
          <div className="results-bar"><p aria-live="polite"><strong>{scopeLoading?'…':results.length}</strong> {results.length===1?'faculty member':'faculty members'}<span className="results-divider"/>Collected profiles</p>{(filterCount>0||currentFilters.query)&&<button className="text-button" onClick={()=>setFilters(emptyFilters)}><RotateCcw size={13}/>Clear filters</button>}</div>
          {scopeLoading?<p className="library-loading" role="status">Loading faculty…</p>:scopeError?<div className="empty-state"><h2>Couldn’t load faculty</h2><button className="secondary-button" onClick={retryDirectory}>Try again</button></div>:results.length?<div className="faculty-grid">{results.map(f=><FacultyCard key={f.id} person={f} university={universityFor(f)} global={nav.mode==='keyword'} onOpen={()=>openFaculty(f.id)}/>)}</div>:<Empty title="No matching faculty" text="Try another keyword or remove a filter. Keywords in one filter match any selection; different filters must all match." onReset={()=>setFilters(emptyFilters)}/>}
        </>}
        {nav.mode!=='agent'&&<footer className="page-footer"><span><span className="sample-dot"/>{nav.mode==='research'&&!selectedFaculty?'Research library':'Collected faculty directory'}</span><span>{nav.mode==='research'?'Papers · Linked faculty':'Official profiles · Research & publications'}</span></footer>}
      </main>

    </div>

  </>;
}

function Empty({title,text,onReset}:{title:string;text:string;onReset:()=>void}) {return <div className="empty-state"><Search size={30}/><h2>{title}</h2><p>{text}</p><button className="secondary-button" onClick={onReset}>Reset search</button></div>;}
