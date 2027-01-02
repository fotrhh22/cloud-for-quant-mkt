// Read-only integration smoke test. Run after node scripts/test_chat.mjs.
import assert from 'node:assert/strict';
import {chatRepository} from '../.next/chat-tests/lib/chat-context.mjs';
import {createAgentTools,EvidenceStore} from '../.next/chat-tests/lib/chat-tools.mjs';
import {neon} from '@neondatabase/serverless';

const sql=neon(process.env.DATABASE_URL);
const [seed]=await sql.query(`SELECT p.paper_id,p.title,p.year,p.embedding::text AS embedding,m.faculty_id
 FROM quant_mkt.paper_search p JOIN quant_mkt.paper_faculty_map m USING(paper_id)
 WHERE p.journal='SSRN' AND p.embedding IS NOT NULL AND p.abstract IS NOT NULL
 AND p.published_id IS NULL AND p.year<=extract(year from current_date)
 AND length(p.title) BETWEEN 30 AND 115 ORDER BY p.paper_id LIMIT 1`);
assert(seed);
const store=new EvidenceStore();
const suite=createAgentTools({question:'Find this SSRN paper',store,embed:async()=>JSON.parse(seed.embedding)});
const result=await suite.run('search_research',{queries:[seed.title],faculty_ids:[seed.faculty_id],journal:'SSRN',offset:0,limit:10,from_date:null,to_date:null});
assert(result.papers.every(p=>p.journal==='SSRN'&&p.ssrn&&p.faculty_ids.includes(seed.faculty_id)));
const hit=result.papers.find(p=>p.id===seed.paper_id);
assert(hit);
const detail=await suite.run('get_research',{research_id:hit.ref});
assert.equal(detail.papers[0].id,seed.paper_id);
assert.equal(store.finalize(hit.title).papers[0].id,seed.paper_id);
if(hit.url.startsWith('https://doi.org/10.2139/ssrn.')){
 const byDoi=await chatRepository.getResearch(hit.url);
 assert.equal(byDoi.papers[0].id,hit.id);
}
const stats=await chatRepository.getDirectoryStats();
assert(stats.ssrn_posts>0);
console.log({title:hit.title,year:hit.year,ref:hit.ref,stats});
