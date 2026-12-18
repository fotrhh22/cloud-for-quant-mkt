import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {build} from 'esbuild';
import env from '@next/env';

const catalog=JSON.parse(fs.readFileSync('data/research_labs.json','utf8'));
const expected=new Map(catalog.organizations.map(o=>[o.id,o.people.filter(p=>p.faculty_id&&p.relationships.some(r=>r.status==='current')).map(p=>({id:p.faculty_id,roles:[...new Set(p.relationships.filter(r=>r.status==='current').map(r=>r.role))].sort()}))]));
await build({entryPoints:['src/lib/labs.ts','src/app/api/labs/route.ts'],bundle:true,packages:'external',platform:'node',format:'esm',outbase:'src',outdir:'node_modules/.cache/quant-mkt-labs-tests',outExtension:{'.js':'.mjs'},plugins:[{name:'server-only-test',setup(b){b.onResolve({filter:/^server-only$/},()=>({path:'empty',namespace:'empty'}));b.onLoad({filter:/.*/,namespace:'empty'},()=>({contents:''}));}}]});
env.loadEnvConfig(process.cwd());
const load=name=>import(pathToFileURL(path.resolve('node_modules/.cache/quant-mkt-labs-tests/'+name+'.mjs')));
const {getLabs}=await load('lib/labs');
const result=await getLabs();assert.equal(result.items.length,46);
let links=0;const ids=new Set();
for(const o of result.items){
 const source=catalog.organizations.find(v=>v.id===o.id);assert(source);
 assert.equal(o.description,source.description_en);assert.equal(o.websiteUrl,source.official_site_url);
 assert.equal(o.universityId,source.university_id);assert.equal(o.category,source.category);
 const sort=values=>values.map(v=>({id:v.id,roles:[...v.roles].sort()})).sort((a,b)=>a.id.localeCompare(b.id));
 assert.deepEqual(sort(o.faculty),sort(expected.get(o.id)));
 for(const f of o.faculty){links++;ids.add(f.id);assert(f.roles.every(r=>['Director','Member','Affiliate','Fellow'].includes(r)));}
}
assert.equal(links,82);assert.equal(ids.size,71);
assert.equal(result.items.filter(o=>!o.faculty.length).length,21);
assert.equal(result.items.find(o=>o.name==='AiMark').externalAffiliation,true);
assert.equal(result.items.find(o=>o.name==='Customer Intelligence Lab').faculty.some(f=>f.id==='989f75c9-94f6-5231-aefd-1f8f68fba611'),false);
assert.equal(result.items.find(o=>o.name==='Center for Algorithms, Data, and Market Design at Yale').faculty.length,0);
assert.equal(result.items.find(o=>o.name==='MIT Cryptoeconomics Lab').faculty.length,0);
const {GET}=await load('app/api/labs/route');
const response=await GET(new Request('https://test.example/api/labs'));assert.equal(response.status,200);
const payload=await response.json();assert.deepEqual(payload,result);
assert(!JSON.stringify(payload).includes('postgresql://'));assert(!JSON.stringify(payload).includes('research_focus_ko'));
assert.equal((await GET(new Request('https://test.example/api/labs'))).headers.get('X-Data-Cache'),'memory');
console.log(JSON.stringify({organizations:result.items.length,current_links:links,faculty_ids:ids.size,no_current_links:21,checks:'Exact DB/catalog parity, current-only roles, pending/founder exclusion, API projection and cache passed'}));
