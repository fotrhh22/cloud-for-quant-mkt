"""Monthly journal pipeline: recent-three-calendar-month refresh, match, atomic Neon upsert."""
import argparse
import calendar
import concurrent.futures
import json
import re
from datetime import date,datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import collect_marketing_journals as collector
from export_marketing_journal_sql import export
from neon_db import query
from openalex_client import ROOT,set_refresh_mode


def window_start(end,months=3):
    serial=end.year*12+end.month-1-months
    year,month=divmod(serial,12);month+=1
    return date(year,month,min(end.day,calendar.monthrange(year,month)[1]))


def baseline():
    data=json.loads(query("""SELECT json_build_object(
    'faculty',(SELECT json_agg(payload) FROM quant_mkt.directory_faculty_records),
    'journals',(SELECT json_agg(to_jsonb(j)) FROM quant_mkt.marketing_journals j),
    'articles',(SELECT json_agg(to_jsonb(a)-'search_document'-'updated_at') FROM quant_mkt.journal_articles a),
    'links',(SELECT json_agg(to_jsonb(f)) FROM quant_mkt.journal_article_faculty f));"""))
    if not data.get('faculty') or len(data.get('journals') or [])!=6:
        raise ValueError('Neon faculty baseline and six initialized journals are required')
    return data


def restore_records(data):
    names={f['id']:f['name'] for f in data['faculty']};journals={j['id']:j for j in data['journals']};links={}
    for link in data.get('links') or []:
        if link['faculty_id'] not in names:raise ValueError('Broken faculty link in baseline')
        links.setdefault(link['article_id'],[]).append({'faculty_id':link['faculty_id'],'name':names[link['faculty_id']],
          'method':link['match_method'],'author_position':link.get('author_position')})
    records=[]
    for a in data.get('articles') or []:
        metadata=a.get('metadata') or {}
        r={**a,'journal':journals[a['journal_id']]['name'],'faculty_links':links.get(a['id'],[]),
           'sources':metadata.get('sources',[]),'abstract_source':metadata.get('abstract_source')}
        for field in ('published_online','published_print'):
            r[field]=metadata.get(field) or ({'date':a[field],'precision':'day'} if a.get(field) else None)
        records.append(r)
    return records


def indexes_from_neon(data,records):
    indexes=collector.faculty_indexes({'faculty':data['faculty']})
    by_doi,by_author,by_name,names=indexes
    for r in records:
        if not r.get('doi'):continue
        for link in r['faculty_links']:
            by_doi[r['doi']].add(link['faculty_id'])
            position=link.get('author_position')
            author=next((a for a in r.get('authors',[]) if a.get('position')==position),None) if position else None
            if author and author.get('name'):by_name[collector.namekey(author['name'])].add(link['faculty_id'])
    return indexes


def merge_record(old,fresh):
    if not old:return fresh
    if old['journal_id']!=fresh['journal_id']:raise ValueError('Journal changed for existing DOI')
    result={**fresh,'id':old['id']}
    for field in ('doi','openalex_id','abstract','volume','issue','pages','article_number','published_online','published_print'):
        if not result.get(field):result[field]=old.get(field)
    if not fresh.get('abstract'):result['abstract_source']=old.get('abstract_source')
    for field in ('authors','keywords'):
        if not result.get(field):result[field]=old.get(field,[])
    result['sources']=sorted(set(old.get('sources',[])+fresh.get('sources',[])))
    links={l['faculty_id']:l for l in old.get('faculty_links',[])}
    for link in fresh.get('faculty_links',[]):links[link['faculty_id']]=link
    result['faculty_links']=list(links.values())
    if fresh.get('publication_date_basis')=='openalex' and old.get('publication_date_basis')!='openalex':
        for key in ('publication_date','publication_date_precision','publication_date_basis','publication_year','publication_month'):
            result[key]=old[key]
    return result


def merge_snapshot(records,old_records):
    by_id={r['id']:r for r in old_records};by_doi={r['doi']:r for r in old_records if r.get('doi')};by_oa={r['openalex_id']:r for r in old_records if r.get('openalex_id')}
    out=[]
    for r in records:
        old=by_id.get(r['id']) or by_doi.get(r.get('doi')) or by_oa.get(r.get('openalex_id'))
        out.append(merge_record(old,r))
    if len({r['id'] for r in out})!=len(out):raise ValueError('Duplicate article after baseline reconciliation')
    return out


def validate(results,journals):
    expected={j['id'] for j in journals}
    if len(results)!=6 or {r['journal']['id'] for r in results}!=expected:raise ValueError('Incomplete journal set')
    for r in results:
        if r['errors'] or len(r['crossref_queries'])!=3 or not r['openalex_queries'] or not all(q['complete'] for q in r['crossref_queries']+r['openalex_queries']):
            raise ValueError('Incomplete API pagination; Neon was not updated')


def import_sql(seed,commit=False):
    schema=(ROOT/'db/migrations/009_marketing_journal_library.sql').read_text()
    def body(s):return re.sub(r'^(?:BEGIN|COMMIT);\s*$', '',s,flags=re.M)
    return "BEGIN;\nSET LOCAL lock_timeout='15s';\nSET LOCAL statement_timeout='75s';\nSELECT pg_advisory_xact_lock(hashtext('quant_mkt.journal-library-refresh'));\n"+body(schema)+'\n'+body(seed)+"\nSELECT json_build_object('staged_articles',(SELECT count(*) FROM journal_import_stage),'total_articles',(SELECT count(*) FROM quant_mkt.journal_articles),'total_research',(SELECT count(*) FROM quant_mkt.journal_articles WHERE is_research));\n"+('COMMIT;\n' if commit else 'ROLLBACK;\n')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--as-of',default=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat());p.add_argument('--execute',action='store_true');p.add_argument('--sync',action='store_true');p.add_argument('--validate-sql',action='store_true');p.add_argument('--workers',type=int,choices=range(1,4),default=2);p.add_argument('--output',type=Path,default=ROOT/'data/journal_refresh');args=p.parse_args()
    if args.sync and args.validate_sql:p.error('--sync and --validate-sql are mutually exclusive')
    if (args.sync or args.validate_sql) and not args.execute:p.error('Database validation/import requires --execute')
    end=date.fromisoformat(args.as_of);start=window_start(end);folder=args.output;folder.mkdir(parents=True,exist_ok=True)
    report={'started_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),'status':'planned','window_start':start.isoformat(),'window_end':end.isoformat(),'normalization_start':'2022-01-01','synced':False,'sql_rolled_back':False,'llm_calls':0}
    report_path=folder/'last-run.json'
    def save():collector.write(report_path,report)
    if not args.execute:save();print(json.dumps(report));return
    lock=folder/'refresh.lock'
    try:
        with lock.open('x') as f:f.write(report['started_at'])
    except FileExistsError:raise SystemExit('Another journal refresh holds refresh.lock')
    try:
        report.update(status='running',stage='neon_baseline');save();data=baseline();old_records=restore_records(data)
        policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text())
        journals=[{'id':re.sub('[^a-z0-9]+','-',j['name'].lower()).strip('-'),'name':j['name'],'issn':j['sources'][0]['issn_l'],'source_ids':j['source_ids']} for j in policy['journals'] if j['group']=='marketing']
        if {j['id'] for j in journals}!={j['id'] for j in data['journals']}:raise ValueError('Neon and policy journal sets differ')
        indexes=indexes_from_neon(data,old_records);collector.OUT=folder/'collection';set_refresh_mode()
        report.update(stage='crossref_openalex_matching',faculty_count=len(data['faculty']),before_articles=len(old_records));save()
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
            results=list(pool.map(lambda j:collector.collect(j,start.isoformat(),end.isoformat(),True,indexes,normalization_start='2022-01-01'),journals))
        validate(results,journals)
        for result in results:result['records']=merge_snapshot(result['records'],old_records)
        records=[r for result in results for r in result['records']]
        snapshot={'period_start':start.isoformat(),'period_end':end.isoformat(),'checked_at':datetime.now(ZoneInfo('Asia/Seoul')).isoformat(),'journals':[r['journal'] for r in results],'records':records,'summary':collector.summary(results)}
        seed=export(snapshot);collector.write(folder/'catalog.json',snapshot);(folder/'upsert.sql').write_text(seed)
        old_ids={r['id'] for r in old_records};report.update(stage='sql_ready',staged_articles=len(records),new_articles=sum(r['id'] not in old_ids for r in records),journals=snapshot['summary']);save()
        if args.sync or args.validate_sql:
            report['stage']='neon_import' if args.sync else 'neon_rollback_validation';save()
            output=query(import_sql(seed,commit=args.sync))
            receipt=next(json.loads(line) for line in reversed(output.splitlines()) if line.startswith('{'))
            if receipt['total_articles']<len(old_records):raise ValueError('Unexpected article count decrease')
            report.update(synced=args.sync,sql_rolled_back=args.validate_sql,receipt=receipt)
        report.update(status='success',stage='finished')
    except Exception as e:
        report.update(status='failed',error_type=type(e).__name__)
        # Do not dump provider responses, SQL text, environment values or credentials.
        print(json.dumps({'status':'failed','stage':report.get('stage'),'error_type':type(e).__name__}),flush=True)
        raise SystemExit(1) from None
    finally:
        report['finished_at']=datetime.now(ZoneInfo('Asia/Seoul')).isoformat();save();lock.unlink(missing_ok=True)
    print(json.dumps({k:report.get(k) for k in ('status','window_start','window_end','staged_articles','new_articles','synced','sql_rolled_back')}))


if __name__=='__main__':main()
