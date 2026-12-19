"""Live, deterministic Source-ID + existing-keyword OpenAlex conference pilot.

No AI, embeddings or database writes. Retains query provenance and decisions.
"""
import argparse
import collections
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from openalex_client import api, set_refresh_mode
from publication_text_utils import text_abstract

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {'NeurIPS': 'S4363606243', 'ICML': 'S4306419644'}
VERSION = 'conference-source-keyword-v1'
SEED_PATTERN = r'\b(marketing|advertis\w*|consumer\w*|customer\w*|pricing|price|retail\w*|brand\w*|purchase\w*|shopping|assortment|recommender|recommendation|auction\w*|marketplace\w*|e.commerce|willingness.to.pay|revenue.management|click.through|satiation|user.preferences)\b'
STRONG = r'\b(?:marketing|advertis\w*|ad auctions?|ad bidding|ad allocation|ad budgets?|click through|clickthrough|consumer (?:behavior|behaviour|choice|preferences?|demand|welfare|heterogeneity|search|decisions?|learning|valuation)|customer (?:churn|retention|lifetime value|segmentation|acquisition|satisfaction|behavior|behaviour|targeting)|retail\w*|brand (?:choice|loyalty|preferences?|competition)|purchas\w*|shopping|product assortments?|dynamic pricing|personalized pricing|personalised pricing|contextual pricing|optimal pricing|online pricing|pricing strateg\w*|price discrimination|price optimization|price optimisation|price elasticity|willingness to pay|revenue management|online marketplaces?|e commerce|ecommerce|platform competition|two sided markets?)\b'
ADJACENT = r'\b(?:recommendation\w*|recommenders?|recommender systems?|collaborative filtering|auctions?|bilateral trade|market design|mechanism design)\b'
WEAK = r'\b(?:recommend\w*|auctions?|pricing|prices?|satiation|incentive\w*|user preferences?)\b'
MARKET = r'\b(?:goods|products?|items?|buyers?|sellers?|sales|revenues?|consumers?|customers?|shopping|retail|marketplaces?|e commerce|ecommerce|social media|online platforms?)\b'
DECISION = r'\b(?:choic\w*|preferenc\w*|satiation|revenue\w*|demand|conversion|click\w*|incentiv\w*|pricing|prices?|recommend\w*|purchas\w*)\b'
INCIDENTAL = r'\b(?:such as|for example|e g|implications for|including|applications? (?:include|including|to)|can be (?:used|applied))\b'


def norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', (value or '').lower()).strip()


def seeds(catalog):
    counts = collections.defaultdict(set)
    names = {}
    for faculty in catalog['faculty']:
        for work in faculty.get('research_works', []):
            for keyword in work.get('openalex_keywords', []):
                name = keyword.get('display_name') or ''
                if keyword.get('id') and re.search(SEED_PATTERN, name, re.I):
                    counts[keyword['id']].add(work['id'])
                    names[keyword['id']] = name
    return [{'id': k, 'name': names[k], 'existing_paper_count': len(v)}
            for k, v in sorted(counts.items())]


def classify(work, source_id, seed_map):
    primary = work.get('primary_location') or {}
    source = primary.get('source') or {}
    title = work.get('title') or work.get('display_name') or ''
    abstract = text_abstract(work) or ''
    keywords = work.get('keywords') or []
    hits = [k for k in keywords if k.get('id') in seed_map]
    signals = []
    if source.get('id', '').rsplit('/', 1)[-1] != source_id:
        decision, reason = 'exclude', 'primary_source_id_mismatch'
    elif work.get('is_retracted') or work.get('is_pulled'):
        decision, reason = 'exclude', 'retracted_or_pulled'
    elif 'workshop' in norm(primary.get('raw_source_name')) or 'workshop' in norm(title):
        decision, reason = 'exclude', 'workshop_record'
    elif not hits:
        decision, reason = 'uncertain', 'api_keyword_match_not_in_returned_metadata'
    elif re.search(STRONG, norm(title)):
        decision, reason = 'include', 'direct_market_signal_in_title'
        signals = [title]
    elif re.search(ADJACENT, norm(title)):
        decision, reason = 'include', 'adjacent_recommendation_or_market_design_in_title'
        signals = [title]
    else:
        for sentence in re.split(r'(?<=[.!?])\s+', abstract):
            clean = norm(sentence)
            strong = re.search(STRONG, clean)
            contextual = re.search(WEAK, clean) and re.search(MARKET, clean) and re.search(DECISION, clean)
            if (strong or contextual) and not re.search(INCIDENTAL, clean):
                signals.append(sentence.strip())
        if signals:
            decision, reason = 'include', 'market_context_in_abstract'
        elif abstract:
            if re.search(STRONG, norm(abstract)):
                decision, reason = 'uncertain', 'market_mentioned_only_as_application_example'
            else:
                decision, reason = 'exclude', 'no_market_context_in_available_text'
        else:
            decision, reason = 'uncertain', 'missing_abstract_without_direct_title_signal'
    return {'id': work['id'], 'title': title, 'year': work.get('publication_year'),
            'doi': work.get('doi'), 'url': primary.get('landing_page_url') or work.get('doi') or work['id'],
            'source_id': source.get('id'), 'source_name': source.get('display_name'),
            'raw_source_name': primary.get('raw_source_name'), 'decision': decision, 'reason': reason,
            'matched_keywords': hits, 'keywords': keywords, 'abstract': abstract,
            'evidence': signals[:2], 'rule_version': VERSION}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=ROOT / 'data/conference_marketing_live')
    parser.add_argument('--cached', action='store_true', help='Reuse responses for an identical request')
    args = parser.parse_args()
    if not args.cached:
        set_refresh_mode()
    args.out.mkdir(parents=True, exist_ok=True)
    keyword_seeds = seeds(json.loads((ROOT / 'data/faculty_catalog.json').read_text()))
    seed_map = {k['id']: k for k in keyword_seeds}
    (args.out / 'keyword_seeds.json').write_text(json.dumps(keyword_seeds, ensure_ascii=False, indent=2))
    requests = []
    results = {}
    for name, source_id in SOURCES.items():
        source = api('sources/' + source_id)
        requests.append({'endpoint': 'sources/' + source_id})
        if source['id'].rsplit('/', 1)[-1] != source_id or source.get('type') != 'conference':
            raise ValueError('Unexpected conference source response')
        works = {}
        batches = [keyword_seeds[i:i+40] for i in range(0, len(keyword_seeds), 40)]
        for index, batch in enumerate(batches, 1):
            ids = '|'.join(k['id'].removeprefix('https://openalex.org/') for k in batch)
            query = {'filter': f'primary_location.source.id:{source_id},keywords.id:{ids}',
                     'per-page': 200, 'cursor': '*'}
            while True:
                response = api('works', query)
                requests.append({'endpoint': 'works', 'params': dict(query), 'count': response.get('meta', {}).get('count'), 'returned': len(response.get('results', []))})
                for work in response.get('results', []):
                    works[work['id']] = work
                cursor = response.get('meta', {}).get('next_cursor')
                if not response.get('results') or not cursor:
                    break
                query['cursor'] = cursor
            print(json.dumps({'conference': name, 'keyword_batch': index, 'batches': len(batches), 'unique_works': len(works)}), flush=True)
        rows = [classify(w, source_id, seed_map) for w in works.values()]
        rows.sort(key=lambda r: (r['decision'], -(r['year'] or 0), r['title']))
        results[name] = {'source': {k: source.get(k) for k in ('id', 'display_name', 'type', 'works_count')},
                         'count': len(rows), 'decisions': dict(collections.Counter(r['decision'] for r in rows)),
                         'without_abstract': sum(not r['abstract'] for r in rows), 'records': rows}
        (args.out / f'{name.lower()}.json').write_text(json.dumps(results[name], ensure_ascii=False, indent=2))
        (args.out / 'requests.json').write_text(json.dumps(requests, ensure_ascii=False, indent=2))
    summary = {'checked_at': datetime.now(timezone.utc).isoformat(), 'rule_version': VERSION,
               'date_restriction': None, 'keyword_seed_count': len(keyword_seeds), 'request_count': len(requests), 'response_mode': 'cache_allowed' if args.cached else 'live_refresh',
               'model_calls': 0, 'neon_writes': 0, 'conferences': {k: {a: b for a, b in v.items() if a != 'records'} for k, v in results.items()}}
    (args.out / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    history_path = args.out / 'run_history.json'
    history = json.loads(history_path.read_text()) if history_path.exists() else []
    history.append(summary)
    history_path.write_text(json.dumps(history, ensure_ascii=False, indent=2))
    lines = ['# Live OpenAlex conference keyword collection', '',
             'Counts are unique OpenAlex Work IDs, not guaranteed unique intellectual papers. No year restriction. No AI or database writes.', '',
             '| Conference | Retrieved | Include | Exclude | Uncertain |', '| --- | ---: | ---: | ---: | ---: |']
    for name, group in results.items():
        counts = group['decisions']
        lines.append(f"| {name} | {group['count']} | {counts.get('include', 0)} | {counts.get('exclude', 0)} | {counts.get('uncertain', 0)} |")
    for status in ('include', 'exclude', 'uncertain'):
        lines += ['', '## ' + status, '', '| Conference | Year | Title | Matched keywords | Rule |', '| --- | ---: | --- | --- | --- |']
        for name, group in results.items():
            for row in group['records']:
                if row['decision'] != status:
                    continue
                title = row['title'].replace('|', '\\|')
                keywords = '; '.join(k['display_name'] for k in row['matched_keywords']).replace('|', '\\|')
                lines.append(f"| {name} | {row['year']} | [{title}]({row['url']}) | {keywords} | {row['reason']} |")
    (args.out / 'REPORT.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps(summary, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
