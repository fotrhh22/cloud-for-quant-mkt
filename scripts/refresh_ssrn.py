"""Full OpenAlex SSRN snapshot, six topics plus directory authors. Default is dry run."""
import argparse, collections, datetime, gzip, json, re, unicodedata
import openalex_client as oa
from neon_db import query, ROOT

TOPICS = 'T11161|T12384|T11536|T10609|T13355|T11437'
SOURCE = 'S4210172589'
CACHE = ROOT/'data/ssrn_snapshot'
FIELDS = 'id,doi,title,publication_year,type,locations,authorships,keywords,topics,is_retracted,abstract_inverted_index'

def fetch_scope(scope, today):
    cursor = '*'
    works = {}
    filters = f'locations.source.id:{SOURCE},{scope},from_publication_date:2022-01-01,to_publication_date:{today}'
    while cursor:
        page = oa.api('works', {'filter':filters,'select':FIELDS,'per_page':100,'cursor':cursor})
        meta = page['meta']
        if meta.get('timed_out'):
            raise ValueError('Incomplete OpenAlex response')
        before = len(works)
        works.update((w['id'],w) for w in page['results'])
        if len(works) == meta['count']:
            break
        cursor = meta.get('next_cursor')
        if before == len(works) or not cursor:
            raise ValueError('Incomplete SSRN pagination')
    return works

def author_names(work):
    return {norm(name) for a in work['authorships']
            for name in (a.get('raw_author_name'),a['author'].get('display_name')) if name}

def faculty_works(faculty,today):
    ids=sorted({i.rsplit('/',1)[-1] for f in faculty for i in f['ids'] or []})
    if not ids or not all(re.fullmatch('A[0-9]+',i) for i in ids):
        raise ValueError('Invalid roster author IDs')
    works={}
    def collect(batch):
        try:
            works.update(fetch_scope('author.id:'+'|'.join(batch),today))
        except oa.APIError as error:
            if len(batch)<2 or 'HTTP_504' not in str(error):
                raise
            mid=len(batch)//2
            collect(batch[:mid])
            collect(batch[mid:])
    for start in range(0,len(ids),40):
        collect(ids[start:start+40])
    missing=[f for f in faculty if not f['ids']]
    for person in missing:
        name=person['name']
        found=fetch_scope('raw_author_name.search:'+name,today)
        works.update({k:w for k,w in found.items() if norm(name) in author_names(w)})
    print('Roster:',len(faculty),'name fallback:',len(missing),'faculty works:',len(works),flush=True)
    return works

# Known list-index omission. Recheck the live record and roster on every run.
CHECK_DOIS = ('10.2139/ssrn.5294893',)

def supplement(works,faculty,today):
    ids={a for person in faculty for a in person['ids'] or []}
    indexed={doi(loc.get('doi')) for w in works.values() for loc in w['locations']}
    for candidate in CHECK_DOIS:
        if candidate in indexed:
            continue
        try:
            w=oa.api('works/https://doi.org/'+candidate)
        except oa.APIError as error:
            if 'HTTP_404' in str(error):continue
            raise
        if (w.get('is_pulled') or w.get('is_retracted')
            or not '2022-01-01' <= w['publication_date'] <= str(today)
            or not any(a['author']['id'] in ids for a in w['authorships'])
            or not any(doi(l.get('doi'))==candidate and
                       (l.get('source') or {}).get('id','').endswith('/'+SOURCE)
                       for l in w['locations'])):
            continue
        works[w['id']]={k:w[k] for k in FIELDS.split(',')}

def download(faculty,reuse_topics=False):
    if not reuse_topics:oa.set_refresh_mode()
    oa.CACHE = CACHE/'pages'
    oa.CACHE.mkdir(parents=True,exist_ok=True)
    today = datetime.datetime.now(datetime.timezone.utc).date()
    if reuse_topics:
        with gzip.open(CACHE/'works.json.gz') as f:
            works={w['id']:w for w in json.load(f) if any(
                t['id'].split('/')[-1] in TOPICS.split('|') for t in w['topics'])}
    else:
        works=fetch_scope('topics.id:'+TOPICS,today)
    if len(works)<12000:raise ValueError('Incomplete topic scope')
    extra=faculty_works(faculty,today)
    if not extra:raise ValueError('Empty faculty scope')
    print('Topic works:',len(works),'overlap:',len(works.keys() & extra.keys()),flush=True)
    works.update(extra)
    supplement(works,faculty,today)
    tmp = CACHE/'snapshot.tmp'
    with gzip.open(tmp,'wt') as f:
        json.dump(list(works.values()),f)
    tmp.replace(CACHE/'works.json.gz')
    print('Fetched',len(works))

def norm(t):
    return re.sub('[^a-z0-9]', '', unicodedata.normalize('NFKD',t or '').lower())

def doi(t):
    return (t or '').lower().removeprefix('https://doi.org/')

def authors_match(a,b):
    if not a or len(a)!=len(b):
        return False
    remaining=list(b)
    for x in a:
        matches=[y for y in remaining if (
            x['id']==y['id'] if x['id'] and y['id'] else
            bool(x['orcid'] and x['orcid']==y['orcid']))]
        if len(matches)!=1:
            return False
        remaining.remove(matches[0])
    return True

def author(a):
    return dict(id=a.get('openalex_id') or a.get('id'),name=a.get('display_name') or a.get('name') or '',
                orcid=(a.get('orcid') or '').split('/')[-1].lower())

def baseline():
    return json.loads(query("""
    WITH papers AS (
      SELECT w->>'id' id,w->>'doi' doi,w->>'title' title,w->>'venue' journal,
             w->>'year' AS year,w->'authors' authors
      FROM quant_mkt.directory_faculty_records f
      CROSS JOIN LATERAL jsonb_array_elements(f.payload->'research_works') w
      WHERE coalesce(w->>'venue_type','journal') <> 'conference'
      UNION ALL
      SELECT openalex_id,doi,title,j.name,publication_year::text,authors
      FROM quant_mkt.journal_articles a JOIN quant_mkt.marketing_journals j ON j.id=a.journal_id WHERE is_research
    )
    SELECT json_build_object('papers',(SELECT json_agg(p) FROM papers p),
    'faculty',(SELECT json_agg(json_build_object('id',f.faculty_id,'name',f.payload->>'name',
       'ids',coalesce(s.payload->'author_ids',f.payload->'openalex_author_ids')))
       FROM quant_mkt.directory_faculty_records f LEFT JOIN quant_mkt.faculty_openalex_sync s USING(faculty_id)));
    """))

def publication(w,lookup,titles,authors):
    for l in w['locations']:
        d=doi(l.get('doi'))
        source=l.get('source') or {}
        if (d and not d.startswith('10.2139/') and source.get('type')=='journal'
                and l.get('is_published') and l.get('raw_type')=='journal-article'):
            return dict(doi=d,journal=source['display_name'],year=w['publication_year'] if d==doi(w['doi']) else None,method='locations')
    paper=lookup.get(w['id']) or lookup.get(doi(w['doi']))
    method='identifier'
    if not paper:
        choices={p['doi']:p for p in titles[norm(w['title'])]
                 if authors_match(authors,[author(a) for a in p['authors'] or []])}
        if len(choices)!=1:
            return None
        paper=next(iter(choices.values()))
        method='title_authors'
    return dict(doi=doi(paper['doi']),journal=paper['journal'],year=paper['year'],method=method)

def prepare(works,db,old):
    lookup={}
    titles=collections.defaultdict(list)
    for p in db['papers']:
        if doi(p['doi']).startswith('10.2139/'):continue
        if p['id']:lookup[p['id']]=p
        if p['doi']:
            lookup[doi(p['doi'])]=p
            titles[norm(p['title'])].append(p)
    ids={a:f['id'] for f in db['faculty'] for a in f['ids'] or []}
    fallback=[f for f in db['faculty'] if not f['ids']]
    if not ids or not lookup:raise ValueError('Missing directory baseline')
    rows={}
    parents={}
    seen={}
    def root(i):
        while i!=parents[i]:i=parents[i]
        return i
    def link(i,key):
        other=seen.setdefault(key,i)
        parents[root(i)]=root(other)
    previous={d:r for r in old for d in r['dois']}
    by_id={r['id']:r for r in old}
    for w in works:
        i=w['id']
        parents[i]=i
        authors=[author(a['author']) for a in w['authorships']]
        aids=[a['id'] for a in authors]
        if aids and all(aids) and norm(w['title']):
            link(i,(norm(w['title']),tuple(sorted(aids))))
        people={ids[a] for a in aids if a in ids}
        names=author_names(w)
        people.update(f['id'] for f in fallback if norm(f['name']) in names)
        ds={doi(l.get('doi')) for l in w['locations'] if doi(l.get('doi')).startswith('10.2139/ssrn.')}
        link_url=i
        for location in w['locations']:
            hit=re.search(r'ssrn\.com/(?:[^ ]*[?&]abstract_?id=|abstract=)([0-9]+)',location.get('landing_page_url') or '',re.I)
            if hit:
                link_url='https://ssrn.com/abstract='+hit[1]
                link(i,link_url)
        if doi(w['doi']) in ds:preferred=doi(w['doi'])
        else:preferred=min(ds,default='')
        if i in by_id:ds.update(by_id[i]['dois'])
        pub=publication(w,lookup,titles,authors)
        for d in sorted(ds):
            link(i,d)
            if d in previous:pub=pub or previous[d]['publication']
        if i in by_id:pub=pub or by_id[i]['publication']
        if pub and pub['doi']:link(i,pub['doi'])
        abstract=' '.join(t for _,t in sorted((pos,t) for t,positions in (w.get('abstract_inverted_index') or {}).items() for pos in positions))
        kw=[dict(id=k['id'],name=k['display_name']) for k in w['keywords'] if k.get('id') and k.get('display_name')]
        topics=[t['id'].split('/')[-1] for t in w['topics']]
        article=dict(authors=authors,keywords=kw,abstract=abstract or None,
                     url='https://doi.org/'+preferred if preferred else link_url)
        rows[i]=dict(id=i,active=not w.get('is_retracted',False),year=w['publication_year'],title=w['title'],
                     dois=sorted(ds),topics=topics,faculty=sorted(people),publication=pub,article=article)
    groups=collections.defaultdict(list)
    for i in rows:groups[root(i)].append(rows[i])
    for group in groups.values():
        best=max(group,key=lambda x:(x['active'],bool(x['dois']),bool(x['article']['abstract']),x['year'],x['id']))
        for row in group:
            row['representative']=best['id']
            for key in ('topics','faculty','dois'):
                best[key]=sorted(set(best[key]+row[key]))
            best['publication']=best['publication'] or row['publication']
        for row in group:
            a=row['article']
            row['search_text']=' '.join([row['title'],a['abstract'] or '']+[k['name'] for k in a['keywords']+a['authors']]).lower()
    return list(rows.values())

def sync(rows, additions):
    date_rows='\n'.join(d+'\t'+(str(y) if y else r'\N') for d,y in additions.items())
    date_copy=("COPY quant_mkt.ssrn_crossref_dates(doi,posted_year) FROM stdin;\n"+date_rows+"\n\\.") if additions else ""

    fields=list(rows[0])
    changes=','.join(fields[1:])
    ddl=(ROOT/'db/migrations/011_ssrn.sql').read_text()
    payload='\n'.join(json.dumps(r,ensure_ascii=False).replace('\\','\\\\') for r in rows)
    sql=f"""BEGIN;
    SELECT pg_advisory_xact_lock(210011);
    {ddl}
    {(ROOT/'db/migrations/012_ssrn_posted.sql').read_text()}
    {date_copy}
    CREATE TEMP TABLE incoming (data jsonb) ON COMMIT DROP;
    COPY incoming FROM stdin;
{payload}
\\.
    DO $$ BEGIN
      IF (SELECT count(*) FROM incoming) < (SELECT count(*)*.9 FROM quant_mkt.ssrn_works WHERE active)
      THEN RAISE EXCEPTION 'Unexpected SSRN count drop'; END IF;
    END $$;
    INSERT INTO quant_mkt.ssrn_works AS w (id,{changes})
    SELECT x.id,{','.join('x.'+f for f in fields[1:])}
    FROM incoming CROSS JOIN LATERAL jsonb_populate_record(null::quant_mkt.ssrn_works,data) x
    ON CONFLICT (id) DO UPDATE SET ({changes})=({','.join('excluded.'+k for k in fields[1:])}),updated_at=now()
    WHERE ({','.join('w.'+k for k in fields[1:])}) IS DISTINCT FROM ({','.join('excluded.'+k for k in fields[1:])});
    UPDATE quant_mkt.ssrn_works SET active=false,updated_at=now()
    WHERE active AND id NOT IN (SELECT data->>'id' FROM incoming);
    WITH years AS (
        SELECT w.id,min(c.posted_year) AS y
        FROM quant_mkt.ssrn_works w
        LEFT JOIN LATERAL unnest(w.dois) d(doi) ON true
        LEFT JOIN quant_mkt.ssrn_crossref_dates c ON c.doi=d.doi
        WHERE w.active GROUP BY w.id
    )
    UPDATE quant_mkt.ssrn_works w SET posted_year=years.y,updated_at=now()
    FROM years WHERE w.id=years.id AND w.posted_year IS DISTINCT FROM years.y;
    CREATE INDEX IF NOT EXISTS ssrn_display_year ON quant_mkt.ssrn_works
      ((coalesce(posted_year,year)) DESC,id) WHERE active AND representative=id;
    COMMIT;"""
    print(query(sql))

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',action='store_true')
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    db=baseline()
    if args.refresh:download(db['faculty'])
    with gzip.open(CACHE/'works.json.gz') as f:works=json.load(f)
    if len(works)<12000 or len(works)!=len({w['id'] for w in works}):
        raise ValueError('Incomplete snapshot')
    old=[]
    if query("SELECT to_regclass('quant_mkt.ssrn_works') IS NOT NULL")=='t':
        old=json.loads(query("SELECT coalesce(json_agg(json_build_object('id',id,'dois',dois,'publication',publication) ORDER BY active,id),'[]') FROM quant_mkt.ssrn_works"))
    rows=prepare(works,db,old)
    visible=[r for r in rows if r['active'] and r['id']==r['representative']]
    print(dict(source=len(rows),visible=len(visible),publications=collections.Counter((r['publication'] or {}).get('method') for r in visible),
               linked=sum(bool(r['faculty']) for r in visible),working=sum(bool(r['faculty']) and not r['publication'] for r in visible)),flush=True)
    if args.execute:
        from ssrn_dates import resolve
        additions=resolve({d for r in rows for d in r['dois']})
        sync(rows,additions)

if __name__=='__main__':main()
