'use client';
import { useEffect, useState, type ReactNode } from 'react';
import { publicData, peekPublicData, preloadPublicData } from '@/lib/client-data-cache';
import { Search, X, ExternalLink, ChevronLeft, ChevronRight, RotateCcw } from 'lucide-react';
import ResearchKeywordFilter from './research-keyword-filter';
import type { LibraryArticle,ResearchMetadata,ResearchResults,ResearchKeyword,ResearchKeywordResults } from '@/lib/research-types';

const months=['January','February','March','April','May','June','July','August','September','October','November','December'];
const topics=[
 ['T11161','Consumer Market Behavior and Pricing'],['T12384','Customer churn and segmentation'],
 ['T11536','Consumer Retail Behavior Studies'],['T10609','Digital Marketing and Social Media'],
 ['T13355','Marketing and Advertising Strategies'],['T11437','Digital Platforms and Economics']
];
type Filters={topic?:string;status?:string;year:string;month:string;journal:string};
const all:Filters={year:'',month:'',journal:''};
function Article({article:a,renderFaculty,onKeyword}:{article:LibraryArticle;renderFaculty:(id:string)=>ReactNode;onKeyword:(keyword:{id:string;name:string})=>void}){
 const [expanded,setExpanded]=useState(false);
 const date=a.datePrecision==='year'?String(a.year):a.month?`${months[a.month-1]} ${a.year}`:String(a.year);
 return <article className="library-article"><div className="library-article-meta"><span>{a.journal}</span><span>{date}{a.yearSource==='openalex'?' · OpenAlex year':''}</span>{a.volume&&<span>Vol. {a.volume}{a.issue?` · Issue ${a.issue}`:''}</span>}</div><h2><a href={a.url} target="_blank" rel="noreferrer">{a.title}<ExternalLink size={15}/></a></h2><p className="library-authors">{a.authors.map(author=>author.name).join(', ')}</p>
 {a.publication&&<a className="text-button ssrn-publication" href={'https://doi.org/'+a.publication.doi} target="_blank" rel="noreferrer">Published in {a.publication.journal}{a.publication.year&&` (${a.publication.year})`} <ExternalLink size={13}/></a>}
 {a.keywords.length>0&&<div className="publication-keywords"><span className="paper-keyword-label">Keywords</span><div className="paper-keyword-items">{(expanded?a.keywords:a.keywords.slice(0,5)).map(k=><button key={k.id} className="paper-keyword" onClick={()=>onKeyword(k)}>{k.name}</button>)}{a.keywords.length>5&&<button className="paper-keyword-more" onClick={()=>setExpanded(!expanded)}>{expanded?'Show less':`+${a.keywords.length-5} more`}</button>}</div></div>}
 {a.abstract&&<details className="library-abstract"><summary>Abstract</summary><p>{a.abstract}</p></details>}
 {a.facultyIds.length>0&&<div className="library-faculty"><p>Faculty in the directory</p><div className="library-faculty-grid">{a.facultyIds.map(id=><div key={id}>{renderFaculty(id)}</div>)}</div></div>}
 </article>;
}

export default function ResearchBrowser({renderFaculty,onFacultyNeeded,ssrn}:{ssrn:boolean;renderFaculty:(id:string)=>ReactNode;onFacultyNeeded:(ids:string[])=>Promise<void>}){
 const [metadata,setMetadata]=useState<ResearchMetadata|null>(peekPublicData<ResearchMetadata>('/api/research/options')??null);const [metaError,setMetaError]=useState(false);const [retry,setRetry]=useState(0);
 const [ssrnYears,setSsrnYears]=useState<number[]>([]);
 useEffect(()=>{
   if(!ssrn)return;
   let active=true;
   publicData<number[]>('/api/research/ssrn?years=1').then(y=>{if(active)setSsrnYears(y);}).catch(()=>{if(active)setMetaError(true);});
   return()=>{active=false;};
 },[ssrn,retry]);
 const [selectedJournal,setSelectedJournal]=useState<string|null>(ssrn?'':null);
 const [keywords,setKeywords]=useState<ResearchKeyword[]>([]);const [keywordOptions,setKeywordOptions]=useState<ResearchKeyword[]>([]);
 const [facetOpen,setFacetOpen]=useState(false),[facetQuery,setFacetQuery]=useState(''),[facetSearch,setFacetSearch]=useState(''),[facetTotal,setFacetTotal]=useState(0),[facetLoading,setFacetLoading]=useState(false),[facetError,setFacetError]=useState(false),[facetRetry,setFacetRetry]=useState(0);
 const [linkError,setLinkError]=useState(false);
 const [filters,setFilters]=useState<Filters>(all);const [query,setQuery]=useState('');const [debouncedQuery,setDebouncedQuery]=useState('');const [page,setPage]=useState(1);
 const [results,setResults]=useState<ResearchResults|null>(null);const [loading,setLoading]=useState(true);const [error,setError]=useState(false);const [resultRetry,setResultRetry]=useState(0);
 useEffect(()=>{
  setMetaError(false);if(ssrn)return;let active=true;
  publicData<ResearchMetadata>('/api/research/options').then(data=>{if(active)setMetadata(data);}).catch(()=>{if(active){setMetaError(true);setLoading(false);}});
  return()=>{active=false;};
 },[retry,ssrn]);
 useEffect(()=>{const timer=setTimeout(()=>setDebouncedQuery(query.trim()),250);return()=>clearTimeout(timer);},[query]);
 useEffect(()=>{const timer=setTimeout(()=>setFacetSearch(facetQuery.trim()),200);return()=>clearTimeout(timer);},[facetQuery]);
 const scopeParams=new URLSearchParams();if(filters.year)scopeParams.set('year',filters.year);if(filters.month)scopeParams.set('month',filters.month);if(filters.journal)scopeParams.set('journal',filters.journal);if(debouncedQuery)scopeParams.set('q',debouncedQuery);
 if(filters.topic)scopeParams.set('topic',filters.topic);
 if(filters.status)scopeParams.set('status',filters.status);
 const scopeKey=scopeParams.toString();const resultParams=new URLSearchParams(scopeParams);resultParams.set('page',String(page));keywords.map(k=>k.id).sort().forEach(id=>resultParams.append('keyword',id));
 const resultUrl=(ssrn?'/api/research/ssrn?':'/api/research?')+resultParams;
 useEffect(()=>{
  if(selectedJournal===null)return;let active=true;setLoading(!peekPublicData(resultUrl));setError(false);setLinkError(false);
  publicData<ResearchResults>(resultUrl).then(data=>{if(active){setResults(data);setLoading(false);void onFacultyNeeded(data.items.flatMap(a=>a.facultyIds)).catch(()=>{if(active)setLinkError(true);});}}).catch(()=>{if(active){setError(true);setLoading(false);}});
  return()=>{active=false;};
 },[selectedJournal,resultUrl,resultRetry,onFacultyNeeded]);
 useEffect(()=>{
  if(!facetOpen||selectedJournal===null)return;let active=true;setFacetLoading(true);setFacetError(false);
  const params=new URLSearchParams(scopeKey);if(facetSearch)params.set('keywordQuery',facetSearch);
  publicData<ResearchKeywordResults>((ssrn?'/api/research/ssrn?facet=keywords&':'/api/research/keywords?')+params).then(data=>{if(active){setKeywordOptions(data.items);setFacetTotal(data.total);setFacetLoading(false);}}).catch(()=>{if(active){setFacetError(true);setFacetLoading(false);}});
  return()=>{active=false;};
 },[facetOpen,selectedJournal,scopeKey,facetSearch,facetRetry,ssrn]);
 function update(next:Filters){setLoading(true);setResults(null);setFilters(next);setPage(1);}
 function search(value:string){setQuery(value);setPage(1);}
 function selectKeywords(values:ResearchKeyword[]){setLoading(true);setKeywords(values);setPage(1);}
 function clear(){if(filters.status||filters.topic||filters.year||filters.month||query||debouncedQuery||keywords.length||page!==1){update({...all,journal:selectedJournal??''});setQuery('');setDebouncedQuery('');setKeywords([]);}}
 function chooseJournal(id:string){setFacetOpen(false);setFacetQuery('');setFacetSearch('');setKeywords([]);setKeywordOptions([]);setSelectedJournal(id);setFilters({...all,journal:id});setQuery('');setDebouncedQuery('');setPage(1);setResults(null);setLoading(true);setError(false);}
 function journalHome(){setFacetOpen(false);setFacetQuery('');setFacetSearch('');setKeywords([]);setKeywordOptions([]);setSelectedJournal(null);setFilters(all);setQuery('');setDebouncedQuery('');setPage(1);setResults(null);}
 const years=ssrn?ssrnYears:Array.from(new Set(metadata?.periods.map(p=>p.year)??[]));
 const selected=metadata?.journals.find(j=>j.id===selectedJournal);
 const abbreviations:Record<string,string>={'Marketing Science':'MS','Journal of Marketing Research':'JMR','Journal of Marketing':'JM','Quantitative Marketing and Economics':'QME','International Journal of Research in Marketing':'IJRM','Journal of Retailing':'JR'};
 const pages=results?Math.max(1,Math.ceil(results.total/results.pageSize)):1;
 return <div className="research-browser">{!ssrn&&selectedJournal!==null&&<button className="breadcrumb" onClick={journalHome}><ChevronLeft size={16}/>Journals</button>}<div className="page-heading"><span className="eyebrow">FROM PAPERS TO PEOPLE</span><h1>{ssrn?'SSRN':selectedJournal===null?'Explore Research':selected?.name??'All Research'}</h1><p>{ssrn?'Years reflect the earliest SSRN posting recorded by Crossref. OpenAlex years are labeled when posting dates are unavailable.':selectedJournal===null?'Choose a journal. Discover its research and the faculty behind it.':'Browse publications by year, month, or research topic.'}</p></div>
 {!ssrn&&metadata&&<div className="library-scope">{(selected?.count??metadata.total).toLocaleString()} published papers <span>·</span> {selected?'Selected journal':`${metadata.journals.length} journals`} <span>·</span> {years.length?`2022–${Math.max(...years)}`:'Published research'}</div>}
 {metaError?<div className="empty-state"><h2>Research library unavailable</h2><p>We couldn’t load the research library.</p><button className="secondary-button" onClick={()=>{if(!ssrn)setLoading(true);setRetry(n=>n+1);}}>Try again</button></div>:selectedJournal===null?<>{!metadata?<p className="library-loading" role="status">Loading journals…</p>:<><div className="journal-list-toolbar"><span>SELECT A JOURNAL</span><button className="text-button" onClick={()=>chooseJournal('')}>Browse all research<ChevronRight size={14}/></button></div><div className="journal-grid">{metadata.journals.map(j=><button key={j.id} className="journal-card" aria-label={`Explore ${j.name}`} onPointerEnter={()=>preloadPublicData('/api/research?journal='+encodeURIComponent(j.id)+'&page=1')} onFocus={()=>preloadPublicData('/api/research?journal='+encodeURIComponent(j.id)+'&page=1')} onClick={()=>chooseJournal(j.id)}><span className="journal-mark">{abbreviations[j.name]??'JR'}</span><div><h2>{j.name}</h2><p>{j.count.toLocaleString()} publications</p></div><ChevronRight size={17} className="journal-enter"/></button>)}</div></>}</>:<>
 <div className="search-field library-search"><Search size={20}/><input type="search" maxLength={200} autoComplete="off" aria-label="Search research" placeholder="Search titles, abstracts, or keywords" value={query} onChange={e=>search(e.target.value)}/>{query&&<button className="icon-button" aria-label="Clear research search" onClick={()=>search('')}><X size={16}/></button>}</div>
 <div className={ssrn?"library-filters ssrn-filters":"library-filters journal-inner-filters"}><label>Year<select aria-label="Research year" value={filters.year} disabled={!ssrn&&!metadata} onChange={e=>update({...filters,year:e.target.value,month:''})}><option value="">All years</option>{years.map(year=><option value={year} key={year}>{year}</option>)}</select></label>{ssrn?<><label>Topic<select value={filters.topic??''} onChange={e=>update({...filters,topic:e.target.value})}><option value="">All topics</option>{topics.map(([id,name])=><option value={id} key={id}>{name}</option>)}</select></label>
 <label>Publication status<select value={filters.status??''} onChange={e=>update({...filters,status:e.target.value})}><option value="">All</option><option value="published">Published</option><option value="unconfirmed">Publication unconfirmed</option></select></label></>:<label>Month<select aria-label="Research month" value={filters.month} disabled={!ssrn&&!metadata} onChange={e=>update({...filters,month:e.target.value})}><option value="">All months</option>{months.map((month,i)=><option key={month} value={i+1}>{month}</option>)}</select></label>}<ResearchKeywordFilter options={keywordOptions} selected={keywords} loading={facetLoading} total={facetTotal} error={facetError} onRetry={()=>setFacetRetry(n=>n+1)} onOpen={setFacetOpen} onSearch={setFacetQuery} onChange={selectKeywords}/></div>
 <div className="results-bar library-results"><p role="status">{loading?'Loading research…':error?'Research unavailable':<><strong>{results?.total.toLocaleString()??0}</strong> {ssrn?'papers':'publications'}</>}</p><button className="text-button" onClick={clear} disabled={!ssrn&&!metadata}><RotateCcw size={13}/>Reset filters</button></div>
 {error?<div className="empty-state"><h2>Couldn’t load publications</h2><button className="secondary-button" onClick={()=>setResultRetry(n=>n+1)}>Try again</button></div>:loading?<div className="library-loading" aria-label="Loading publications">Loading publications…</div>:results?.items.length?<><div className="library-articles">{results.items.map(a=><Article key={a.id} article={a} renderFaculty={id=>renderFaculty(id)??<button className="text-button" onClick={()=>{setLinkError(false);void onFacultyNeeded([id]).catch(()=>setLinkError(true));}}>{linkError?'Retry loading faculty':'Loading faculty…'}</button>} onKeyword={k=>{if(!keywords.some(v=>v.id===k.id)&&keywords.length<30)selectKeywords([...keywords,{...k,count:keywordOptions.find(v=>v.id===k.id)?.count??0}]);}}/>)}</div><nav className="library-pagination" aria-label="Research pages"><span>{((results.page-1)*results.pageSize+1).toLocaleString()}–{Math.min(results.page*results.pageSize,results.total).toLocaleString()} of {results.total.toLocaleString()}</span><div><button className="secondary-button" disabled={page<=1} onClick={()=>setPage(n=>n-1)}><ChevronLeft size={15}/>Previous</button><span>{page} / {pages}</span><button className="secondary-button" disabled={page>=pages} onClick={()=>setPage(n=>n+1)}>Next<ChevronRight size={15}/></button></div></nav></>:<div className="empty-state"><Search size={28}/><h2>No matching research</h2><p>Try another search term, month, year, or journal.</p><button className="secondary-button" onClick={clear}>Show all research</button></div>}
 </>}
 </div>;
}
