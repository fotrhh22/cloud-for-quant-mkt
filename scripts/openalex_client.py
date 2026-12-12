"""Cached OpenAlex GET client. Secrets stay in headers, never URLs/cache/logs."""
import gzip,hashlib,json,os,threading,time,urllib.request,urllib.parse,urllib.error
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CACHE=ROOT/'data/openalex_collection/cache';CACHE.mkdir(parents=True,exist_ok=True)
LOCK=threading.Lock();LAST=0;COOLDOWN=0;LAST_WAIT_LOG=0
REFRESH_AFTER=0
def set_refresh_mode():
 global REFRESH_AFTER
 REFRESH_AFTER=time.time()
def refresh_requested():return REFRESH_AFTER>0
class APIError(Exception):pass
def api(endpoint,params=None):
 global LAST,COOLDOWN,LAST_WAIT_LOG
 params=params or {};url='https://api.openalex.org/'+endpoint+'?'+urllib.parse.urlencode(params)
 path=CACHE/(hashlib.sha256(url.encode()).hexdigest()+'.json.gz')
 if path.exists() and path.stat().st_mtime>=REFRESH_AFTER:return json.loads(gzip.decompress(path.read_bytes()))
 key=os.environ.get('OPENALEX_API_KEY')
 if not key:
  for env_file in [ROOT/'.env',ROOT/'.env.local']:
   if env_file.exists():
    for line in env_file.read_text().splitlines():
     if line.startswith('OPENALEX_API_KEY='):key=line.split('=',1)[1].strip().strip('\"\x27')
 if not key:raise APIError('OPENALEX_API_KEY_missing')
 attempt=0
 while attempt<3:
  while True:
   with LOCK:cooldown=max(0,COOLDOWN-time.monotonic())
   if cooldown<=0:break
   time.sleep(min(cooldown,20))
  with LOCK:
   delay=.14-(time.monotonic()-LAST)
   if delay>0:time.sleep(delay)
   LAST=time.monotonic()
  try:
   req=urllib.request.Request(url,headers={'Authorization':'Bearer '+key,'User-Agent':'QuantMarketingDirectory/1.0'})
   with urllib.request.urlopen(req,timeout=45) as response:data=json.load(response)
   temp=path.with_suffix('.'+str(threading.get_ident())+'.tmp');temp.write_bytes(gzip.compress(json.dumps(data,ensure_ascii=False).encode()));temp.replace(path);return data
  except urllib.error.HTTPError as e:
   try:reason=json.loads(e.read()).get('reason','')
   except Exception:reason=''
   if e.code==429 and reason=='first_dollar':
    attempt+=1
    if attempt>=3:raise APIError('new_account_pacing_retry_limit') from None
    wait=min(60,max(2,int(float(e.headers.get('Retry-After','30')))))
    with LOCK:
     notify=time.monotonic()-LAST_WAIT_LOG>60;COOLDOWN=max(COOLDOWN,time.monotonic()+wait)
     if notify:LAST_WAIT_LOG=time.monotonic()
    if notify:print(json.dumps({'openalex_wait_seconds':wait,'reason':'new_account_pacing'}),flush=True)
    continue
   if e.code==429 and ('budget' in reason or 'balance' in reason):raise APIError('daily_budget_exhausted') from None
   if e.code not in [429,500,502,503] or attempt==2:raise APIError(f'HTTP_{e.code}:{reason}') from None
   time.sleep(2**attempt);attempt+=1
  except (TimeoutError,urllib.error.URLError):
   if attempt==2:raise APIError('network_timeout_or_connection_failure') from None
   time.sleep(2**attempt);attempt+=1
 raise APIError('request_failed')
