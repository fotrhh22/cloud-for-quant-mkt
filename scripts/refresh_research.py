"""Monthly worker: offline staging, completeness/drop guard, then atomic Neon import."""
import argparse,json,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def guard(before,after,allow_large_drop=False):
 old={f['id']:len(f.get('research_works',[])) for f in before['faculty']};new={f['id']:len(f.get('research_works',[])) for f in after['faculty']}
 if set(old)!=set(new):raise ValueError('Faculty roster changed during research refresh')
 total_old=sum(old.values());total_new=sum(new.values());drops=[{'faculty_id':fid,'before':n,'after':new[fid]} for fid,n in old.items() if n>0 and (new[fid]==0 or n>=4 and new[fid]<n*.5)]
 global_drop=bool(total_old and total_new<total_old*.8)
 if (drops or global_drop) and not allow_large_drop:raise ValueError(f'Research drop guard: {len(drops)} faculty flagged; total {total_old} -> {total_new}. Neon was not updated.')
 return {'before_links':total_old,'after_links':total_new,'drop_flags':drops,'large_drop_override':allow_large_drop}

def main():
 p=argparse.ArgumentParser();p.add_argument('--all',action='store_true');p.add_argument('--refresh',action='store_true');p.add_argument('--sync',action='store_true');p.add_argument('--bootstrap-neon',action='store_true');p.add_argument('--allow-large-drop',action='store_true');args=p.parse_args()
 if args.bootstrap_neon and not args.all:p.error('--bootstrap-neon requires --all')
 dest=ROOT/'data/refresh_runs';dest.mkdir(parents=True,exist_ok=True);report={'started_at':datetime.now(timezone.utc).isoformat(),'status':'running','all_faculty':args.all,'synced':False};out=dest/'last-run.json'
 def write():out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 def run(script,*flags):report['stage']=script;write();subprocess.run([sys.executable,str(ROOT/'scripts'/script),*flags],cwd=ROOT,check=True)
 lock=dest/'refresh.lock'
 try:
  with lock.open('x') as f:f.write(report['started_at'])
 except FileExistsError:raise SystemExit('Another refresh owns data/refresh_runs/refresh.lock; inspect it before restarting.')
 try:
  write()
  if args.bootstrap_neon:run('bootstrap_openalex_job.py')
  before=json.loads((ROOT/'data/faculty_catalog.json').read_text());flags=[]
  if args.all:flags.append('--all')
  if args.refresh:flags.append('--refresh')
  run('collect_research_id_or_name.py',*flags);run('apply_publication_lookup.py');run('finalize_openalex_research.py');run('rebuild_research_catalog.py')
  after=json.loads((ROOT/'data/faculty_catalog.json').read_text());report['validation']=guard(before,after,args.allow_large_drop);report['faculty_count']=len(after['faculty']);write()
  if args.sync:
   run('sync_openalex_research.py','--research-only','--faculty-ids-file',str(ROOT/'data/openalex_publication_lookup/faculty_ids.json'));report['synced']=True;run('sync_publication_review.py')
  report['status']='success'
 except Exception as e:
  report['status']='failed';report['error_type']=type(e).__name__;raise
 finally:
  report['finished_at']=datetime.now(timezone.utc).isoformat();write();lock.unlink(missing_ok=True)
if __name__=='__main__':main()
