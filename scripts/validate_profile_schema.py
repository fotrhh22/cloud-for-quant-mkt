"""Disposable local PostgreSQL validation; never reads .env or connects to Neon."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

def main():
    root=Path(tempfile.mkdtemp(prefix='quant-profile-pg-',dir='/private/tmp'));data=root/'data';socket=root/'socket';socket.mkdir();started=False
    results=[]
    def run(args):
        r=subprocess.run(args,text=True,capture_output=True)
        if r.returncode:raise RuntimeError(r.stderr+'\n'+r.stdout)
        return (r.stdout+r.stderr).strip()
    try:
        run(['initdb','-D',str(data),'-A','trust','--no-locale','-E','UTF8'])
        run(['pg_ctl','-D',str(data),'-l',str(root/'server.log'),'-o',f"-k {socket} -c listen_addresses=''",'-w','start']);started=True
        files=['db/schema.sql','db/migrations/001_profile_sources.sql','db/seeds/001_universities.sql','db/seeds/002_keywords.sql','db/checks/core_smoke.sql','db/seeds/003_compiani_pilot.sql','db/seeds/003_compiani_pilot.sql','db/checks/profile_pilot.sql']
        for file in files:
            output=run(['psql','-h',str(socket),'-d','postgres','-X','-v','ON_ERROR_STOP=1','-f',file]);results.append({'file':file,'status':'passed','notices':[line for line in output.splitlines() if 'PASS:' in line]})
        report={'checked_on':'2026-12-10','database':'disposable local PostgreSQL; Unix socket only','remote_neon_changed':False,'checks':results}
        Path('data/collection/2026-12-10/schema_validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps(report,ensure_ascii=False,indent=2))
    finally:
        if started:run(['pg_ctl','-D',str(data),'-m','fast','-w','stop'])
        shutil.rmtree(root)

if __name__=='__main__':main()
