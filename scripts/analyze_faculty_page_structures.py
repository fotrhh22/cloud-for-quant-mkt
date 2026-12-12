"""Small, reproducible structural probe of the first faculty row in each school.

No LLM calls, browser installs, PDFs, images, or database writes. Save compressed
HTML once and produce compact features for reviewing reusable crawler families.
"""
import argparse
import concurrent.futures
import gzip
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen

ROSTER = Path('data/collection/2026-12-10/verification/ROSTER.md')
OUT = Path('data/collection/2026-12-11/page_structure_audit')


def first_rows():
    rows = []; school = None; taken = False
    for line in ROSTER.read_text().splitlines():
        hit = re.match(r'## (\d+)\. (.*)', line)
        if hit:
            school, title = int(hit[1]), hit[2]; taken = False; continue
        if not school or taken or not line.startswith('| ') or line.startswith(('| 교수', '| ---')):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')]
        person_link = re.search(r'\[([^]]+)\]\(([^)]+)\)', cells[0])
        source_link = re.search(r'\[[^]]+\]\(([^)]+)\)', cells[3])
        name = person_link[1] if person_link else re.sub(r' \(joint\)$', '', cells[0])
        url = person_link[2] if person_link else source_link[1]
        rows.append(dict(school=school, university_school=title, name=name,
                         roster_url=url, url=url, roster_link_kind='person' if person_link else 'appointment_evidence'))
        taken = True
    assert [r['school'] for r in rows] == list(range(1, 36)), 'Expected one row for each school'
    return rows


class Probe(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base; self.stack = []; self.text = []; self.headings = []; self.links = []
        self.images = []; self.hooks = []; self.scripts = []; self.current_script = None
        self.jsonld = []; self.metas = []; self.canonical = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        node = dict(tag=tag, attrs=a, text=[])
        self.stack.append(node)
        if tag == 'script': self.current_script = node
        if tag == 'meta' and a.get('name') == 'generator': self.metas.append(a.get('content'))
        if tag == 'link' and a.get('rel') == 'canonical': self.canonical = urljoin(self.base, a.get('href', ''))
        if tag == 'img':
            self.images.append({k: urljoin(self.base, v) if k in ('src', 'data-src', 'data-lazy-src') else v
                                for k, v in a.items() if k in ('src', 'data-src', 'data-lazy-src', 'srcset', 'alt')})
        if tag in ('meta', 'link', 'img', 'input', 'br', 'hr', 'source', 'wbr', 'area', 'base', 'embed', 'param', 'track'):
            self.stack.pop()

    def handle_data(self, data):
        if self.current_script:
            self.current_script['text'].append(data); return
        if any(n['tag'] in ('style', 'noscript', 'svg') for n in self.stack): return
        self.text.append(data)
        for n in self.stack[-8:]: n['text'].append(data)

    def handle_endtag(self, tag):
        idx = next((i for i in range(len(self.stack)-1, -1, -1) if self.stack[i]['tag'] == tag), None)
        if idx is None: return
        n = self.stack[idx]; a = n['attrs']; value = re.sub(r'\s+', ' ', ''.join(n['text'])).strip()
        if re.fullmatch('h[1-6]', tag):
            self.headings.append(dict(tag=tag, text=value[:240], id=a.get('id'), css_class=a.get('class')))
        if tag == 'a' and a.get('href'):
            self.links.append(dict(text=value[:180], url=urljoin(self.base, a['href'])))
        if tag == 'script':
            value = ''.join(n['text'])
            self.scripts.append(dict(src=urljoin(self.base, a['src']) if a.get('src') else None,
                                     type=a.get('type'), id=a.get('id'), inline_chars=len(value)))
            if a.get('type') == 'application/ld+json':
                try: self.jsonld.append(json.loads(value))
                except ValueError: pass
            self.current_script = None
        hook = ' '.join([a.get('id') or '', a.get('class') or ''])
        if hook and re.search(r'biograph|profile|faculty|research|publication|education|accordion|tab-pane|tab-content|degree', hook, re.I):
            self.hooks.append(dict(tag=tag, id=a.get('id'), css_class=a.get('class'), text_chars=len(value), preview=value[:90]))
        self.stack = self.stack[:idx]


def features(body, base, name):
    p = Probe(base); p.feed(body)
    plain = re.sub(r'\s+', ' ', ' '.join(p.text))
    headings = [h for h in p.headings if h['text']]
    htext = ' '.join(h['text'] for h in headings)
    cv = [l for l in p.links if re.search(r'curriculum|\bcv\b|\bvita\b|vitae|resume', l['text'], re.I)]
    personal = [l for l in p.links if re.search(r'personal|homepage|website', l['text'], re.I)]
    body_signals = {key: bool(re.search(pattern, body, re.I)) for key, pattern in {
        'digital_measures': r'dmWebProfiles|digitalmeasures\.com|dm-web-profile-root',
        'utd_people_detail': r"staff-list\.php|people-detail",
        'next_hydration': r'__NEXT_DATA__|self\.__next_f\.push',
        'drupal': r'drupalSettings|/sites/default/files|/core/misc/drupal',
        'wordpress': r'/wp-content/|api\.w\.org',
        'person_jsonld': r'"@type"\s*:\s*"Person"',
        'accordion_or_tabs': r'role=["\']tab|data-bs-toggle|data-toggle=["\']tab|accordion|tab-pane',
        'scholars_discovery': r'elements-api|elements\.symplectic|symplectic|elements-discovery|discovery-api',
    }.items()}
    hints = []
    for pattern in [r'https?://[^\s"\'<>]*staff-list\.php', r'https?://[^\s"\'<>]*digitalmeasures[^\s"\'<>]*',
                    r'https?://[^\s"\'<>]*(?:api|graphql)[^\s"\'<>]*']:
        hints += re.findall(pattern, body, re.I)
    h1 = [h['text'] for h in headings if h['tag']=='h1']
    words = re.findall(r'[a-z]+', name.lower())
    matched = any(all(w in re.findall(r'[a-z]+', h.lower()) for w in words) for h in h1)
    # Feature detection is deliberately not a verdict that a field is unavailable.
    fields = {
        'about_heading': bool(re.search(r'about|biograph|background|research statement|overview', htext, re.I)),
        'education_heading': bool(re.search(r'education|degrees|academic background|professional preparation', htext, re.I)),
        'degree_mention_in_text': bool(re.search(r'Ph\.?\s?D\.?|doctorate|bachelor|master.s degree', plain, re.I)),
        'research_interest_heading': bool(re.search(r'research interests?|expertise|areas of (?:interest|expertise)',htext,re.I)),
        'keywords_heading': bool(re.search(r'\bkeywords?\b',htext,re.I)),
        'works_heading': bool(re.search(r'publications?|working papers?|journal articles|research output|scholarly.*works',htext,re.I)),
        'cv_link_count': len(cv), 'personal_site_link_count': len(personal),
        'name_matched_photo_urls': [i for i in p.images if words and words[-1] in i.get('alt','').lower()][:5],
    }
    return dict(canonical=p.canonical, text_chars=len(plain), h1=h1, name_in_h1=matched,
                heading_count=len(headings), headings=headings[:65], signals=body_signals, fields=fields,
                generator=p.metas, cv_links=cv[:8], personal_links=personal[:8],
                section_hooks=sorted(p.hooks, key=lambda h: bool(h['id']), reverse=True)[:45],
                script_sources=[s['src'] for s in p.scripts if s['src']][-18:],
                embedded_jsonld_types=[o.get('@type') for o in p.jsonld if isinstance(o,dict)],
                public_data_hints=list(dict.fromkeys(hints))[:15])


def probe(row, fetch):
    target = OUT / f"{row['school']:02}.json"; raw = OUT / f"{row['school']:02}.html.gz"
    if not fetch and target.exists():
        cached = json.loads(target.read_text())
        if raw.exists():
            data = gzip.decompress(raw.read_bytes())
            cached.update(status='fetched', **features(data.decode('utf-8',errors='replace'),cached.get('final_url',row['url']),row['name']))
            cached.pop('error',None)
            target.write_text(json.dumps(cached,ensure_ascii=False,indent=2)+'\n')
        return cached
    result = dict(row, checked_at=datetime.now(timezone.utc).isoformat())
    try:
        request = Request(row['url'], headers={'User-Agent':'QuantMarketingResearch/0.1 (public faculty page structure audit)',
                                              'Accept':'text/html,application/xhtml+xml'})
        with urlopen(request, timeout=25) as response:
            result.update(http_status=response.status, final_url=response.url, content_type=response.headers.get('Content-Type',''))
            data = response.read(2_000_001)
            if len(data)>2_000_000: raise ValueError('Page exceeds 2 MB probe limit')
            if not any(t in result['content_type'] for t in ('html','text/plain')): raise ValueError('Not an HTML response')
            body = data.decode(response.headers.get_content_charset() or 'utf-8',errors='replace')
            raw.write_bytes(gzip.compress(data)); result.update(status='fetched', byte_count=len(data), html_file=str(raw),
                                                               sha256=hashlib.sha256(data).hexdigest(), **features(body,response.url,row['name']))
    except HTTPError as exc: result.update(status='http_error',http_status=exc.code,error=str(exc))
    except Exception as exc: result.update(status='fetch_error',error=str(exc))
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    return result


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--fetch',action='store_true');args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True); rows=first_rows()
    overrides = OUT/'target_overrides.json'
    if overrides.exists():
        mapping=json.loads(overrides.read_text())
        for row in rows:
            if str(row['school']) in mapping:row.update(mapping[str(row['school'])])
    (OUT/'targets.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        results=[]
        for row in pool.map(lambda r:probe(r,args.fetch),rows):
            results.append(row)
            print(json.dumps({k:row.get(k) for k in ('school','name','status','http_status','text_chars','name_in_h1')},ensure_ascii=False),flush=True)
    (OUT/'observations.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')


if __name__=='__main__':main()
