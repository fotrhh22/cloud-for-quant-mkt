"""Sync legacy review queue with deterministic publication decisions; no inference calls."""
import json
from openalex_client import ROOT
from neon_db import query
from sync_faculty_catalog import q,payload
from publication_text_utils import decision_for,input_hash

def main():
 queue=json.loads((ROOT/'data/research_ai/pending_queue.json').read_text());policy=json.loads((ROOT/'data/openalex_venue_policy.json').read_text());version=policy['conditional_ai_filter']['classifier_version'];lines=[(ROOT/'db/migrations/006_research_ai_queue.sql').read_text(),f"INSERT INTO quant_mkt.openalex_venue_policies(version,payload) VALUES({policy['version']},{payload(policy)}) ON CONFLICT(version) DO UPDATE SET payload=excluded.payload,updated_at=now();"]
 for w in queue['works']:
  key=(w.get('doi') or w['id']).lower().removeprefix('https://doi.org/');d=decision_for(w,version);status=d['status'];item={**w,'decision':d,'classifier_version':version,'input_hash':input_hash(w,version),'provider':policy['conditional_ai_filter']['provider']}
  if status in {'include','exclude'}:lines.append(f"UPDATE quant_mkt.research_ai_review_queue SET status={q(status)},payload=payload || {payload({'resolved_by':d})},updated_at=now() WHERE work_key={q(key)} AND status IN ('pending','review');")
  lines.append(f"INSERT INTO quant_mkt.research_ai_review_queue(work_key,input_hash,classifier_version,status,payload) VALUES({q(key)},{q(item['input_hash'])},{q(version)},{q(status)},{payload(item)}) ON CONFLICT(work_key,input_hash,classifier_version) DO UPDATE SET status=excluded.status,payload=excluded.payload,updated_at=now();")
 sql='BEGIN; DO $review_queue$ BEGIN\n'+'\n'.join(lines)+'\nEND $review_queue$; COMMIT;\nSELECT classifier_version,status,count(*) FROM quant_mkt.research_ai_review_queue GROUP BY classifier_version,status ORDER BY 1,2;';print(query(sql))
if __name__=='__main__':main()
