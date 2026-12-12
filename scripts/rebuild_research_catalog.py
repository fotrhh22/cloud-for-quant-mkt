"""Update research + raw keyword counts while preserving existing faculty/assets."""
import json
from openalex_client import ROOT
from openalex_keyword_counts import enrich_faculty

def rebuild():
 path=ROOT/'data/faculty_catalog.json';cat=json.loads(path.read_text());records={r['faculty_id']:r for r in json.loads((ROOT/'data/openalex_collection/results.json').read_text())['records']}
 assert {f['id'] for f in cat['faculty']}==set(records),'Research/catalog faculty IDs differ'
 for f in cat['faculty']:
  r=records[f['id']];f.update(research_works=r['research_works'],research_status=r['status'],openalex_author_ids=r['author_ids'],research_checked_on=r.get('checked_on'));enrich_faculty(f)
 cat['summary']={**cat.get('summary',{}),'university_count':len(cat['universities']),'faculty_count':len(cat['faculty']),'faculty_with_research':sum(bool(f['research_works']) for f in cat['faculty']),'research_work_links':sum(len(f['research_works']) for f in cat['faculty'])}
 path.write_text(json.dumps(cat,ensure_ascii=False,indent=2)+'\n');(ROOT/'data/faculty_catalog_summary.json').write_text(json.dumps(cat['summary'],ensure_ascii=False,indent=2)+'\n');return cat['summary']
if __name__=='__main__':print(json.dumps(rebuild()))
