"""Crossref posted years. Keep successful negative results separately from transport failures."""
import json
import re
import time
import urllib.request
import urllib.error
from neon_db import ROOT, query

def posted(record):
    parts = (record.get('posted') or {}).get('date-parts') or [[]]
    y = parts[0][0] if parts[0] else None
    return y if isinstance(y, int) and 1900 <= y <= 2100 else None

def lookup(dois):
    cache = ROOT/'data/ssrn_snapshot/dates.json'
    cache.parent.mkdir(exist_ok=True, parents=True)
    result = json.loads(cache.read_text()) if cache.exists() else {}
    pending = sorted(set(dois)-result.keys())
    print('New Crossref DOI lookups:',len(pending),flush=True)
    for start in range(0,len(pending),165):
        batch = pending[start:start+165]
        if not all(re.fullmatch(r'10\.2139/ssrn\.\d+',d) for d in batch):
            raise ValueError('Unexpected SSRN DOI')
        url = 'https://api.crossref.org/works?rows=200&select=DOI,posted&filter='+','.join('doi:'+d for d in batch)
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url,timeout=40) as response:
                    msg=json.load(response)['message']
                if len(msg['items'])!=msg['total-results']:
                    raise ValueError('Incomplete Crossref response')
                break
            except (urllib.error.URLError,TimeoutError) as error:
                if attempt==3:raise
                time.sleep(max(3**attempt,int(getattr(error,'headers',{}).get('Retry-After','3'))))
        records={r['DOI'].lower():r for r in msg['items']}
        result.update({d:posted(records.get(d,{})) for d in batch})
        cache.write_text(json.dumps(result))
        time.sleep(1.1)
    return {d:result[d] for d in dois}

def resolve(dois):
    existing={}
    if query("SELECT to_regclass('quant_mkt.ssrn_crossref_dates') IS NOT NULL")=='t':
        existing=json.loads(query("SELECT coalesce(json_object_agg(doi,posted_year),'{}') FROM quant_mkt.ssrn_crossref_dates"))
    additions=lookup(set(dois)-existing.keys())
    return additions
