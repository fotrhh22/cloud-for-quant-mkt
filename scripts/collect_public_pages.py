"""Collect public HTML evidence without downloading PDFs, images, or site assets.

Input: JSON list of {id, url} objects. Saves text, links, headings and fetch status.
This only collects evidence; it does NOT infer Quant membership or completeness.
"""
import argparse
import concurrent.futures
import hashlib
import json
import re
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


class Extractor(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.skip = 0
        self.parts = []
        self.links = []
        self.images = []
        self.headings = []
        self.active_link = None
        self.active_heading = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ('script', 'style', 'noscript', 'svg'):
            self.skip += 1
        if self.skip:
            return
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'p', 'li', 'div', 'br', 'tr'):
            self.parts.append('\n')
        if tag == 'a':
            self.active_link = {'url': urljoin(self.base, attrs.get('href', '')), 'text': []}
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5'):
            self.active_heading = {'level': tag, 'text': []}
        if tag == 'img':
            self.images.append({k: (urljoin(self.base, v) if k in ('src', 'data-src') else v)
                                for k, v in attrs.items() if k in ('src', 'data-src', 'alt', 'srcset')})

    def handle_endtag(self, tag):
        if tag in ('script', 'style', 'noscript', 'svg'):
            self.skip = max(0, self.skip - 1)
            return
        if self.skip:
            return
        if tag == 'a' and self.active_link:
            self.active_link['text'] = re.sub(r'\s+', ' ', ''.join(self.active_link['text'])).strip()
            self.links.append(self.active_link)
            self.active_link = None
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5') and self.active_heading:
            self.active_heading['text'] = re.sub(r'\s+', ' ', ''.join(self.active_heading['text'])).strip()
            self.headings.append(self.active_heading)
            self.active_heading = None
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'p', 'li', 'div', 'tr', 'section'):
            self.parts.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)
            if self.active_link is not None:
                self.active_link['text'].append(data)
            if self.active_heading is not None:
                self.active_heading['text'].append(data)


def collect(item, output):
    result = {**item, 'fetched_at': datetime.now(timezone.utc).isoformat()}
    try:
        req = Request(item['url'], headers={'User-Agent': 'QuantMarketingResearch/0.1 (public academic directory verification)', 'Accept': 'text/html,application/xhtml+xml'})
        with urlopen(req, timeout=25) as response:
            result.update(http_status=response.status, final_url=response.url,
                          content_type=response.headers.get('Content-Type', ''),
                          etag=response.headers.get('ETag'))
            if not any(x in result['content_type'].lower() for x in ('html', 'text/plain')):
                result['status'] = 'non_html_not_downloaded'
            else:
                body = response.read(4_000_001)
                if len(body) > 4_000_000:
                    raise ValueError('HTML exceeds 4MB limit')
                result['content_sha256'] = hashlib.sha256(body).hexdigest()
                parser = Extractor(response.url)
                parser.feed(body.decode(response.headers.get_content_charset() or 'utf-8', errors='replace'))
                lines = [re.sub(r'\s+', ' ', s).strip() for s in ''.join(parser.parts).splitlines()]
                result.update(status='fetched', text='\n'.join(s for s in lines if s), links=parser.links,
                              images=parser.images, headings=parser.headings, byte_count=len(body))
    except HTTPError as exc:
        result.update(status='http_error', http_status=exc.code, error=str(exc))
    except Exception as exc:
        result.update(status='fetch_error', error=str(exc))
    (output / (str(item['id']) + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return {k: result.get(k) for k in ('id', 'status', 'http_status', 'byte_count', 'error')}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--input', required=True)
    ap.add_argument('--output', required=True)
    ap.add_argument('--workers', type=int, default=4)
    args = ap.parse_args()
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    items = json.loads(Path(args.input).read_text())
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(args.workers, 4)) as pool:
        for result in pool.map(lambda item: collect(item, output), items):
            print(json.dumps(result, ensure_ascii=False), flush=True)
