"""Crossref + OpenAlex journal census; no LLM calls or database writes."""
import argparse
import concurrent.futures
import gzip
import hashlib
import html
import json
import re
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import Counter,defaultdict
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from openalex_client import ROOT,api,APIError,set_refresh_mode

OUT=ROOT/'data/journal_collection'
SELECT='DOI,title,author,ISSN,container-title,published,published-online,published-print,issued,abstract,type,volume,issue,page,article-number,URL,relation'
OA_SELECT='id,doi,title,publication_date,publication_year,type,authorships,abstract_inverted_index,keywords,primary_location,biblio,is_retracted,is_paratext'


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n');temp.replace(path)


def doi(value):
    return re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',str(value or '').strip(),flags=re.I).lower() or None


def text(value):
    if isinstance(value,list):value=' '.join(value)
    return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',str(value or '')))).strip()


def namekey(value):
    s=unicodedata.normalize('NFKD',value).casefold().replace('ı','i')
    return ' '.join(re.findall(r'[^\W_]+',''.join(c for c in s if not unicodedata.combining(c)),re.U))


def cr_get(endpoint,params=None,refresh=False):
    url='https://api.crossref.org/'+endpoint
    if params:url+='?'+urllib.parse.urlencode(params)
    cache=OUT/'cache'/('crossref-'+hashlib.sha256(url.encode()).hexdigest()+'.json.gz')
    if cache.exists() and not refresh:
        try:return json.loads(gzip.decompress(cache.read_bytes()))
        except (OSError,ValueError):cache.unlink()
    for attempt in range(3):
        try:
            req=urllib.request.Request(url,headers={'User-Agent':'QuantMarketingCloud/1.0 (journal metadata census)','Accept':'application/json'})
            with urllib.request.urlopen(req,timeout=60) as r:result=json.load(r)
            cache.parent.mkdir(parents=True,exist_ok=True)
            temp=cache.with_suffix('.tmp');temp.write_bytes(gzip.compress(json.dumps(result,ensure_ascii=False).encode()));temp.replace(cache)
            return result
        except urllib.error.HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==2:raise RuntimeError(f'Crossref HTTP {e.code}') from None
            try:delay=min(30,max(2,float(e.headers.get('Retry-After',2**(attempt+1)))))
            except ValueError:delay=2**(attempt+1)
            time.sleep(delay)
        except (urllib.error.URLError,TimeoutError):
            if attempt==2:raise RuntimeError('Crossref connection/timeout') from None
            time.sleep(2**(attempt+1))
    raise RuntimeError('Crossref request failed')


def crossref_works(issns,start,end,refresh=False):
    combined={};audits=[]
    for kind in ('online-pub','print-pub','pub'):
        cursor='*';seen_cursors=set();items=[];expected=None;pages=0
        filters=','.join([*(f'issn:{i}' for i in issns),f'from-{kind}-date:{start}',f'until-{kind}-date:{end}'])
        while True:
            if cursor in seen_cursors:raise RuntimeError('Repeated Crossref cursor')
            seen_cursors.add(cursor)
            message=cr_get('works',{'filter':filters,'rows':1000,'cursor':cursor,'select':SELECT},refresh)['message']
            expected=message['total-results'] if expected is None else expected
            batch=message['items'];items.extend(batch);pages+=1
            if len(batch)<1000:break
            cursor=message.get('next-cursor')
            if not cursor or pages>100:raise RuntimeError('Crossref paging interrupted')
        distinct={doi(w['DOI']):w for w in items}
        audit={'date_filter':kind,'expected':expected,'received':len(items),'unique_dois':len(distinct),'pages':pages,'complete':len(distinct)==expected}
        audits.append(audit);combined.update(distinct)
        if not audit['complete']:raise RuntimeError(f'Crossref count mismatch: {kind}')
    return combined,audits


def openalex_works(journal,start,end):
    result={};audits=[]
    for source in journal['source_ids']:
        cursor='*';seen=set();expected=None;received=0;pages=0
        while cursor:
            if cursor in seen:raise RuntimeError('Repeated OpenAlex cursor')
            seen.add(cursor)
            d=api('works',{'filter':f'primary_location.source.id:{source.rsplit("/",1)[-1]},from_publication_date:{start},to_publication_date:{end}',
                           'per_page':200,'cursor':cursor,'select':OA_SELECT})
            expected=d['meta']['count'] if expected is None else expected
            batch=d['results'];received+=len(batch);pages+=1
            for w in batch:result[w['id']]=w
            if len(batch)<200:break
            cursor=d['meta'].get('next_cursor')
            if pages>100:raise RuntimeError('OpenAlex paging interrupted')
        audits.append({'source_id':source,'expected':expected,'received':received,'pages':pages,'complete':expected==received})
    return result,audits


def cr_date(record,key):
    parts=(record.get(key,{}).get('date-parts') or [[]])[0]
    if not parts:return None
    try:
        value=date(int(parts[0]),int(parts[1]) if len(parts)>1 else 1,int(parts[2]) if len(parts)>2 else 1).isoformat()
    except (ValueError,TypeError):return None
    return {'date':value,'precision':('year','month','day')[min(len(parts),3)-1]}


def abstract_from_oa(index):
    pairs=sorted((p,word) for word,positions in (index or {}).items() for p in positions)
    return ' '.join(word for _,word in pairs) or None


def normalize(journal,cr,oa,start,end):
    dates={k:cr_date(cr,k) for k in ('published-online','published-print','published','issued')}
    candidates=[(k,v) for k,v in dates.items() if v and start<=v['date']<=end]
    if not candidates and oa.get('publication_date') and start<=oa['publication_date']<=end:
        candidates=[('openalex',{'date':oa['publication_date'],'precision':'day'})]
    if not candidates:return None
    field,chosen=candidates[0]
    identifier=doi(cr.get('DOI') or oa.get('doi'))
    title=text(cr.get('title') or oa.get('title'))
    if not title:return None
    if cr and cr.get('type') not in ('journal-article','review'):return None
    if not cr and oa.get('type') not in ('article','review','editorial','letter','erratum'):return None
    # Notices remain in the archive but are labeled separately from research.
    kind='research'
    if oa.get('is_retracted'):kind='retracted'
    elif oa.get('is_paratext') or oa.get('type') in ('editorial','erratum','letter'):kind=oa.get('type') or 'notice'
    elif re.match(r'^(correction\b|corrigendum\b|erratum\b|retraction\b|editorial\b|expression of concern\b|acknowledg|reviewer acknowledg|thanks to.*reviewer|call for papers\b|focus on authors$|executive summaries$|announcement\b|outstanding ijrm.*(?:editors|reviewers)|winner.*(?:award|best article)|fm\s+[ivx]+:|\d{4}.*(?:service awards|ad hoc reviewers))',title,re.I):kind='notice'
    authors=[];oa_authors=oa.get('authorships') or []
    for i,a in enumerate(cr.get('author') or []):
        name=text(' '.join(v for v in (a.get('given'),a.get('family')) if v) or a.get('name'))
        matched=next((x['author'] for x in oa_authors if namekey(x['author'].get('display_name',''))==namekey(name)),{})
        authors.append({'position':i+1,'name':name,'orcid':a.get('ORCID') or matched.get('orcid'),'openalex_id':matched.get('id')})
    if not authors:
        authors=[{'position':i+1,'name':a['author'].get('display_name',''),'orcid':a['author'].get('orcid'),'openalex_id':a['author'].get('id')} for i,a in enumerate(oa_authors)]
    keywords=[{'id':k['id'],'name':k.get('display_name') or k.get('name'),'score':k.get('score')} for k in oa.get('keywords',[]) if k.get('id')]
    keywords=list({k['id']:k for k in keywords}.values())
    biblio=oa.get('biblio') or {};key=identifier or oa['id'];first_date=chosen['date']
    return {'id':str(uuid.uuid5(uuid.NAMESPACE_URL,'quant-marketing-cloud:'+key)),'journal_id':journal['id'],'journal':journal['name'],
            'doi':identifier,'openalex_id':oa.get('id'),'title':title,'abstract':text(cr.get('abstract')) or abstract_from_oa(oa.get('abstract_inverted_index')),
            'abstract_source':'crossref' if cr.get('abstract') else 'openalex' if oa.get('abstract_inverted_index') else None,
            'authors':authors,'keywords':keywords,'publication_date':first_date,'publication_date_precision':chosen['precision'],'publication_date_basis':field,
            'publication_year':int(first_date[:4]),'publication_month':int(first_date[5:7]) if chosen['precision']!='year' else None,
            'published_online':dates['published-online'],'published_print':dates['published-print'],
            'volume':cr.get('volume') or biblio.get('volume'),'issue':cr.get('issue') or biblio.get('issue'),
            'pages':cr.get('page') or biblio.get('first_page'),'article_number':cr.get('article-number'),
            'url':'https://doi.org/'+identifier if identifier else (oa.get('primary_location') or {}).get('landing_page_url') or oa.get('id'),
            'record_kind':kind,'is_research':kind=='research','sources':[*( ['crossref'] if cr else []),*( ['openalex'] if oa else [])],
            'faculty_links':[]}


def faculty_indexes(catalog=None):
    cat=catalog if catalog is not None else json.loads((ROOT/'data/faculty_catalog.json').read_text());by_doi=defaultdict(set);by_author=defaultdict(set);by_name=defaultdict(set)
    names={f['id']:f['name'] for f in cat['faculty']}
    for f in cat['faculty']:
        by_name[namekey(f['name'])].add(f['id'])
        for aid in f.get('openalex_author_ids',[]):by_author[aid].add(f['id'])
        for w in f.get('research_works',[]):
            if doi(w.get('doi')):by_doi[doi(w['doi'])].add(f['id'])
            for a in w.get('authors',[]):
                if a.get('id') in f.get('openalex_author_ids',[]):by_name[namekey(a.get('name',''))].add(f['id'])
    return by_doi,by_author,by_name,names


def connect(record,indexes,oa):
    by_doi,by_author,by_name,names=indexes
    matches={i:{'faculty_id':i,'name':names[i],'method':'existing_doi','author_position':None} for i in by_doi.get(record['doi'],[])}
    # OpenAlex author list can match even if Crossref's spelling differs.
    authors=[*record['authors'],*[{'position':i+1,'name':a['author'].get('display_name',''),'openalex_id':a['author'].get('id')} for i,a in enumerate(oa.get('authorships',[]))]]
    for a in authors:
        for i in by_author.get(a.get('openalex_id'),[]):matches.setdefault(i,{'faculty_id':i,'name':names[i],'method':'openalex_author_id','author_position':a['position']})
    for a in authors:
        for i in by_name.get(namekey(a.get('name','')),[]):matches.setdefault(i,{'faculty_id':i,'name':names[i],'method':'name_or_alias','author_position':a['position']})
    record['faculty_links']=sorted(matches.values(),key=lambda x:x['name'])


def collect(journal,start,end,refresh,indexes,normalization_start=None):
    normalization_start=normalization_start or start
    print(json.dumps({'journal':journal['name'],'status':'collecting'}),flush=True)
    errors=[];cross={};oa={};cr_audit=[];oa_audit=[]
    try:
        meta=cr_get('journals/'+journal['issn'],refresh=refresh)['message']
        journal['issns']=sorted(set([journal['issn'],*meta.get('ISSN',[])]))
        cross,cr_audit=crossref_works(journal['issns'],start,end,refresh)
    except (RuntimeError,ValueError,KeyError) as e:errors.append({'provider':'crossref','error':str(e)})
    try:
        oa,oa_audit=openalex_works(journal,start,end)
        available={doi(w.get('doi')) for w in oa.values()}
        missing=[d for d in cross if d not in available]
        for i in range(0,len(missing),40):
            d=api('works',{'filter':'doi:'+'|'.join('https://doi.org/'+v for v in missing[i:i+40]),'per_page':200,'select':OA_SELECT})
            for w in d['results']:oa[w['id']]=w
    except (APIError,RuntimeError,ValueError,KeyError) as e:errors.append({'provider':'openalex','error':str(e)})
    oa_by_doi={doi(w.get('doi')):w for w in oa.values() if doi(w.get('doi'))}
    records=[];excluded=[];seen=set()
    for identifier,c in cross.items():
        w=oa_by_doi.get(identifier,{})
        r=normalize(journal,c,w,normalization_start,end)
        if r:connect(r,indexes,w);records.append(r);seen.add(identifier)
        else:excluded.append({'doi':identifier,'title':text(c.get('title')),'type':c.get('type'),'reason':'non_article_or_outside_date_scope'})
    for w in oa.values():
        identifier=doi(w.get('doi'))
        if identifier in seen or identifier in cross:continue
        r=normalize(journal,{},w,normalization_start,end)
        if r:connect(r,indexes,w);records.append(r);seen.add(identifier or w['id'])
        else:excluded.append({'openalex_id':w['id'],'title':w.get('title'),'type':w.get('type'),'reason':'non_article_or_outside_date_scope'})
    records.sort(key=lambda r:(r['publication_date'],r['title']),reverse=True)
    write(OUT/'raw'/f"{journal['id']}-crossref.json",list(cross.values()))
    # Full API pages are cached; compact raw OpenAlex slice avoids duplicated reference lists.
    write(OUT/'raw'/f"{journal['id']}-openalex.json",list(oa.values()))
    result={'journal':journal,'period_start':start,'period_end':end,'checked_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),
            'crossref_queries':cr_audit,'openalex_queries':oa_audit,'errors':errors,'excluded':excluded,'records':records}
    write(OUT/f"{journal['id']}.json",result)
    print(json.dumps({'journal':journal['name'],'records':len(records),'errors':errors}),flush=True)
    return result


def summary(results):
    rows=[]
    for result in results:
        records=result['records'];missing={k:sum(not r.get(k) for r in records) for k in ('abstract','keywords','authors','doi','volume','issue')}
        rows.append({'journal':result['journal']['name'],'records':len(records),'research':sum(r['is_research'] for r in records),
                     'notices':sum(not r['is_research'] for r in records),'years':dict(sorted(Counter(r['publication_year'] for r in records).items())),
                     'crossref_only':sum(r['sources']==['crossref'] for r in records),'openalex_only':sum(r['sources']==['openalex'] for r in records),
                     'linked_articles':sum(bool(r['faculty_links']) for r in records),'faculty_links':sum(len(r['faculty_links']) for r in records),
                     'missing':missing,'unknown_month':sum(r['publication_month'] is None for r in records),
                     'api_complete':not result['errors'] and all(q['complete'] for q in result['crossref_queries']+result['openalex_queries']),
                     'errors':result['errors']})
    return rows


def main():
    global OUT
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--start',default='2022-01-01');p.add_argument('--end',default=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat());p.add_argument('--execute',action='store_true');p.add_argument('--refresh',action='store_true');p.add_argument('--workers',type=int,choices=range(1,4),default=2);p.add_argument('--output',type=Path,default=OUT);args=p.parse_args();OUT=args.output
    if date.fromisoformat(args.start)>date.fromisoformat(args.end):raise ValueError('Invalid date range')
    policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text())
    journals=[{'id':re.sub('[^a-z0-9]+','-',j['name'].lower()).strip('-'),'name':j['name'],'issn':j['sources'][0]['issn_l'],'source_ids':j['source_ids']} for j in policy['journals'] if j['group']=='marketing']
    if len(journals)!=6:raise ValueError('Expected six marketing journals')
    print(json.dumps({'journals':len(journals),'start':args.start,'end':args.end,'execute':args.execute,'llm_calls':0,'database_writes':False}),flush=True)
    if not args.execute:return
    if args.refresh:set_refresh_mode()
    indexes=faculty_indexes()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results=list(pool.map(lambda j:collect(j,args.start,args.end,args.refresh,indexes),journals))
    rows=summary(results);all_records=[r for result in results for r in result['records']]
    identifiers=[r['id'] for r in all_records]
    if len(identifiers)!=len(set(identifiers)):raise ValueError('Duplicate article IDs across journals; inspect before export')
    data={'period_start':args.start,'period_end':args.end,'checked_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),'summary':rows,'journals':[r['journal'] for r in results],'records':all_records}
    write(OUT/'catalog.json',data);write(OUT/'summary.json',rows)
    write(OUT/'missing_metadata.json',[{'id':r['id'],'journal':r['journal'],'title':r['title'],'doi':r['doi'],'missing':[k for k in ('abstract','keywords','authors','doi','volume','issue') if not r.get(k)]} for r in all_records if any(not r.get(k) for k in ('abstract','keywords','authors','doi','volume','issue'))])
    print(json.dumps({'total':len(all_records),'journals':rows},ensure_ascii=False),flush=True)
    if any(not r['api_complete'] for r in rows):raise SystemExit(1)


if __name__=='__main__':main()
