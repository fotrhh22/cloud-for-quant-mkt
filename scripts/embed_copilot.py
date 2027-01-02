"""Incremental Workers AI embeddings for the Phase 4 Neon projection."""
import argparse, hashlib, json, math, os, re, subprocess, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
from neon_db import query, ROOT

MODEL = '@cf/baai/bge-m3'
SQL = """select json_build_object('id',paper_id,'title',title,'abstract',abstract,
 'keywords',keywords,'stamp',updated_at,'model',embedding_model,'hash',embedding_hash,
 'valid',coalesce(vector_dims(embedding)=1024 and vector_norm(embedding)>0,false))
 from quant_mkt.paper_search order by paper_id"""
STATS = """select json_build_object('papers',count(*),'vectors',count(embedding),
 'bytes',sum(pg_column_size(embedding)), 'table_bytes',pg_total_relation_size('quant_mkt.paper_search'),
 'database_bytes',pg_database_size(current_database()),'min_norm',min(vector_norm(embedding)),
 'max_norm',max(vector_norm(embedding))) from quant_mkt.paper_search"""

def pending():
    for line in query(SQL).splitlines():
        row = json.loads(line)
        names = sorted(set(k['name'].strip() for k in row['keywords'] if k.get('name')))
        content = '\n'.join(s.strip() for s in (row['title'], row['abstract'], ', '.join(names)) if s and s.strip())
        # Bound unusually long SSRN abstracts before hashing the actual model input.
        if row['id'].startswith('ssrn:'):
            content = content.encode()[:6000].decode(errors='ignore')
        if not content:
            raise ValueError(row['id'])
        digest = hashlib.sha256((MODEL+'\nv1\n'+content).encode()).hexdigest()
        if not row['valid'] or row['model'] != MODEL or row['hash'] != digest:
            yield dict(id=row['id'], stamp=row['stamp'], digest=digest, text=content)

def client():
    account = os.environ['CF_ACCOUNT_ID']
    if not re.fullmatch('[a-f0-9]{32}',account):
        raise ValueError('Invalid account')
    token = os.getenv('CLOUDFLARE_API_TOKEN') or json.loads(subprocess.check_output(
        [ROOT/'node_modules/.bin/wrangler','auth','token','--json']))['token']
    def embed(texts):
        req = urllib.request.Request(f'https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/{MODEL}',
            json.dumps(dict(text=texts)).encode(),{'Authorization':'Bearer '+token,'Content-Type':'application/json'})
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    result = json.load(response)['result']
                break
            except (urllib.error.URLError, TimeoutError) as exc:
                if isinstance(exc, urllib.error.HTTPError) and exc.code in (400,413) and len(texts)>1:
                    mid=len(texts)//2
                    return embed(texts[:mid])[0]+embed(texts[mid:])[0], None
                if isinstance(exc, urllib.error.HTTPError) and exc.code not in (429, 408, 500, 502, 503, 504):
                    raise
                if attempt==3: raise
                print(json.dumps(dict(retry=attempt+1,status=getattr(exc,'code',None))),flush=True)
                time.sleep(2**attempt)
        vectors = result['data']
        if len(vectors)!=len(texts) or any(len(v)!=1024 or not all(map(math.isfinite,v)) or not any(v) for v in vectors):
            raise ValueError('Invalid embedding response')
        return vectors, result.get('usage')
    return embed

def save(group):
    payload = json.dumps(group,separators=(',',':')).replace("'","''")
    n = query(f"""with changed as (
    update quant_mkt.paper_search p set embedding=r.vec::vector,embedding_hash=r.digest,embedding_model='{MODEL}'
    from json_to_recordset('{payload}') as r(id text,stamp timestamptz,digest text,vec text)
    where p.paper_id=r.id and p.updated_at=r.stamp returning p.paper_id)
    select count(*) from changed;""")
    if int(n)!=len(group): raise RuntimeError('Snapshot changed, rerun')

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--limit',type=int)
    parser.add_argument('--batch',type=int,default=16,choices=range(1,101))
    args=parser.parse_args()
    todo=list(pending())
    print(query(STATS),flush=True)
    print(json.dumps(dict(pending=len(todo))),flush=True)
    if not args.execute: return
    if not todo:
        if os.getenv('GITHUB_EVENT_NAME') == 'workflow_dispatch':
            client()(['Research Copilot connection test'])
            print('Workers AI embedding probe passed')
        return
    embed=client()
    todo=todo[:args.limit]
    def run(batch):
        vectors,usage=embed([r['text'] for r in batch])
        return [dict(id=r['id'],stamp=r['stamp'],digest=r['digest'],vec=json.dumps(v)) for r,v in zip(batch,vectors)],usage
    with ThreadPoolExecutor(max_workers=3) as pool:
        for start in range(0,len(todo),args.batch*6):
            chunk=todo[start:start+args.batch*6]
            batches=[chunk[i:i+args.batch] for i in range(0,len(chunk),args.batch)]
            try:
                results=list(pool.map(run,batches))
                save([r for rows,_ in results for r in rows])
            except Exception:
                print(json.dumps(dict(unconfirmed=[r['id'] for r in chunk])),flush=True)
                raise
            print(json.dumps(dict(saved=start+len(chunk), batches=len(results))),flush=True)
    print(query(STATS))
    remaining=len(list(pending()))
    print(json.dumps(dict(remaining=remaining)))
    if remaining and args.limit is None:
        raise RuntimeError('Some papers still require embeddings')
if __name__=='__main__': main()
