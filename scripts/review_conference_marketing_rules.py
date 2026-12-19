"""Audit the saved conference pilot and current rules, without network or AI.

Flags are review targets, not an independently labelled precision/recall set.
The collection results and production classifier are never changed.
"""
import collections
import hashlib
import json
import re
from pathlib import Path

from collect_conference_marketing import INCIDENTAL, SEED_PATTERN, SOURCES, STRONG, classify, norm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'data/conference_marketing_live'
OMITTED_CANDIDATES = r'^(?:demand estimation|demand learning|discrete choice models?|multinomial logit(?: models?)?|choice modeling|choice models?|platform competition|two.sided markets?|revenue optimization|revenue maximization|sponsored search|real.time bidding|market equilibrium)$'
CASES = {
    'PASTA: Pessimistic Assortment Optimization': 'Explicit assortment optimization and customer choice are not recognized.',
    'Selling Data as a Digital Good with Scaling Valuations': 'Explicit buyer/seller data markets and mechanism design in the abstract are missed.',
    'Predicting Choice with Set-Dependent Aggregation': 'Behavioral choice modelling on online platforms is missed.',
    'Real-Time Bidding with Side Information': 'Parenthetical e.g. describes cookies/clicks, but suppresses the advertising evidence.',
    'Revenue-Incentive Tradeoffs in Dynamic Reserve Pricing': 'The dynamic-pricing pattern requires adjacent words and misses reserve pricing.',
    'Bootstrapping Fisher Market Equilibrium and First-Price Pacing Equilibrium': 'Market/pacing equilibrium is missing from the title vocabulary; advertising example is suppressed.',
    'Auction Mechanism Design for Multi-Robot Coordination': 'Auction-title auto-approval admits robot coordination without consumer/marketing applications.',
    'Policy Design for Two-sided Platforms with Participation Dynamics': 'The sole recorded evidence is a GitHub URL; strip URLs before matching and retain substantive evidence.',
    'Autobidding Auctions with LLM-Powered Creatives': 'Current reason says adjacent because title rules run before abstract; this is not a semantic field judgement.',
}


def brief(row):
    fields = ('id', 'conference', 'title', 'year', 'url', 'decision', 'reason', 'matched_keywords', 'evidence')
    return {k: row.get(k) for k in fields}


def main():
    rows = []
    hashes = {}
    for name in ('neurips', 'icml'):
        path = OUT / (name + '.json')
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        rows += [dict(r, conference=name) for r in json.loads(path.read_text())['records']]
    adjacent_with_direct_abstract = []
    for row in rows:
        if row['reason'] != 'adjacent_recommendation_or_market_design_in_title':
            continue
        sentences = [s for s in re.split(r'(?<=[.!?])\s+', row['abstract'])
                     if re.search(STRONG, norm(s)) and not re.search(INCIDENTAL, norm(s))]
        if sentences:
            adjacent_with_direct_abstract.append({**brief(row), 'direct_abstract_sentences': sentences[:2]})
    names, papers = {}, collections.defaultdict(set)
    catalog = json.loads((ROOT / 'data/faculty_catalog.json').read_text())
    for faculty in catalog['faculty']:
        for work in faculty.get('research_works', []):
            for keyword in work.get('openalex_keywords', []):
                if keyword.get('id'):
                    kid = keyword['id']
                    names[kid] = keyword.get('display_name') or ''
                    papers[kid].add(work['id'])
    omitted = [{'id': kid, 'name': name, 'existing_paper_count': len(papers[kid])}
               for kid, name in sorted(names.items())
               if re.search(OMITTED_CANDIDATES, name, re.I) and not re.search(SEED_PATTERN, name, re.I)]
    cases = [{**brief(r), 'review_finding': CASES[r['title']], 'abstract': r['abstract']}
             for r in rows if r['title'] in CASES]
    probes = []
    keyword = {'id': 'https://openalex.org/keywords/online-advertising', 'display_name': 'online advertising'}
    for label, title, abstract in [
        ('example_without_abbreviation', 'A General Algorithm', 'We consider applications such as advertising allocation.'),
        ('same_example_with_abbreviation', 'A General Algorithm', 'We consider applications, e.g. advertising allocation.'),
        ('genuine_study_with_including', 'An Adaptive Method', 'We evaluate online advertising, including a randomized field experiment.'),
        ('unrelated_robotics_auction', 'Auction Mechanism Design for Multi-Robot Coordination', 'We coordinate robot motion and navigation.'),
        ('reserve_pricing_without_abstract', 'Revenue-Incentive Tradeoffs in Dynamic Reserve Pricing', ''),
    ]:
        work = {'id': 'https://openalex.org/W_probe', 'title': title, 'abstract': abstract,
                'keywords': [keyword], 'primary_location': {'source': {'id': 'https://openalex.org/' + SOURCES['ICML']}}}
        result = classify(work, SOURCES['ICML'], {keyword['id']: keyword})
        probes.append({'label': label, 'title': title, 'abstract': abstract,
                       'decision': result['decision'], 'reason': result['reason']})
    duplicates = collections.defaultdict(list)
    for row in rows:
        duplicates[(norm(row['title']), row['year'])].append(row['id'])
    output = {
        'api_calls': 0, 'model_calls': 0, 'production_result_writes': 0, 'input_sha256': hashes,
        'record_count': len(rows), 'decisions': dict(collections.Counter(r['decision'] for r in rows)),
        'reason_counts': dict(collections.Counter(r['reason'] for r in rows)),
        'adjacent_with_direct_abstract_count': len(adjacent_with_direct_abstract),
        'adjacent_with_direct_abstract': adjacent_with_direct_abstract,
        'omitted_seed_examples': omitted,
        'held_incidental_phrase_counts': {phrase: sum(r['reason'] == 'market_mentioned_only_as_application_example' and bool(re.search(r'\b' + phrase + r'\b', norm(r['abstract']))) for r in rows)
                                        for phrase in ('such as', 'including', 'e g', 'for example')},
        'included_with_url_evidence': [brief(r) for r in rows if r['decision'] == 'include' and any('http' in e for e in r['evidence'])],
        'same_title_year_groups': [{'normalized_title': key[0], 'year': key[1], 'work_ids': ids} for key, ids in duplicates.items() if len(ids) > 1],
        'actual_review_cases': cases, 'synthetic_behavior_probes': probes,
        'limitation': 'Flags and selected cases identify rule defects. They do not measure accuracy or identify all false positives/negatives.',
    }
    (OUT / 'rule_review.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    for filename, digest in hashes.items():
        assert hashlib.sha256((OUT / filename).read_bytes()).hexdigest() == digest
    print(json.dumps({k: output[k] for k in ('record_count', 'decisions', 'adjacent_with_direct_abstract_count', 'held_incidental_phrase_counts')}))
    print(json.dumps({'omitted_seed_examples': len(omitted), 'review_cases': len(cases), 'behavior_probes': probes}, ensure_ascii=False))


if __name__ == '__main__':
    main()
