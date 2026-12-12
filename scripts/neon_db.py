"""psql helper: credentials remain in environment, never argv or output."""
import os,re,subprocess
from pathlib import Path
from urllib.parse import urlparse,unquote
ROOT=Path(__file__).resolve().parents[1]
def db_env():
 values={**os.environ}
 for path in [ROOT/'.env',ROOT/'.env.local']:
  if path.exists():
   for line in path.read_text().splitlines():
    m=re.match(r'([A-Z_]+)=(.*)',line)
    if m:values[m[1]]=m[2].strip().strip('\"').strip("'")
 uri=values.get('DATABASE_URL_DIRECT') or values.get('DATABASE_URL')
 if not uri:raise RuntimeError('DATABASE_URL missing')
 u=urlparse(uri)
 return {**os.environ,'PGHOST':u.hostname,'PGPORT':str(u.port or 5432),'PGUSER':unquote(u.username or ''),'PGPASSWORD':unquote(u.password or ''),'PGDATABASE':u.path.lstrip('/'),'PGSSLMODE':'require','PGCHANNELBINDING':'require','PGCONNECT_TIMEOUT':'15'}
def query(sql):
 r=subprocess.run(['psql','-X','-tA','-v','ON_ERROR_STOP=1'],input=sql,text=True,capture_output=True,env=db_env(),timeout=90)
 if r.returncode:raise RuntimeError(r.stderr[:600])
 return r.stdout.strip()
if __name__=='__main__':
 import sys
 print(query(Path(sys.argv[1]).read_text()) if len(sys.argv)>1 else query(sys.stdin.read()))
