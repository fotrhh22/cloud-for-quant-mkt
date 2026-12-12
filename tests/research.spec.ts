import {test,expect} from '@playwright/test';
import {readFileSync} from 'node:fs';
type Paper={id:string;title:string;is_research:boolean;journal_id:string;publication_year:number;publication_month:number|null;keywords:{id:string;name:string}[];faculty_links:{faculty_id:string;name:string}[]};
const data=JSON.parse(readFileSync('data/journal_collection/catalog.json','utf8')) as {records:Paper[];journals:{id:string;name:string}[]};
const papers=data.records.filter(p=>p.is_research);
const latest=[...papers].filter(p=>p.publication_month!==null).sort((a,b)=>b.publication_year-a.publication_year||b.publication_month!-a.publication_month!)[0];
test.beforeEach(async({page})=>{await page.route('**/*',route=>route.request().resourceType()==='image'&&!new URL(route.request().url()).hostname.match(/^(127\.0\.0\.1|localhost)$/)?route.abort():route.continue());});

test('journal APIs reflect Neon data, intersect filters and paginate',async({request})=>{
 const metaResponse=await request.get('/api/research/options');expect(metaResponse.status()).toBe(200);const meta=await metaResponse.json();expect(meta.journals).toHaveLength(6);expect(meta.total).toBe(papers.length);expect(meta.linkedTotal).toBe(papers.filter(p=>p.faculty_links.length>0).length);
 const all=await (await request.get('/api/research')).json();expect(all.total).toBe(papers.length);expect(all.items).toHaveLength(20);expect(all.items.every((a:{id:string})=>papers.some(p=>p.id===a.id))).toBeTruthy();
 const next=await (await request.get('/api/research?page=2')).json();expect(next.items.every((a:{id:string})=>!all.items.some((p:{id:string})=>p.id===a.id))).toBeTruthy();
 const sample=papers.find(p=>p.publication_year===2022&&p.publication_month===3)!;
 const filtered=await (await request.get(`/api/research?year=2022&month=3&journal=${sample.journal_id}`)).json();expect(filtered.total).toBe(papers.filter(p=>p.publication_year===2022&&p.publication_month===3&&p.journal_id===sample.journal_id).length);expect(filtered.items.every((p:{year:number;month:number;journalId:string})=>p.year===2022&&p.month===3&&p.journalId===sample.journal_id)).toBeTruthy();
 const bad=await request.get('/api/research?month=13');expect(bad.status()).toBe(400);
 const literal=await request.get('/api/research?q='+encodeURIComponent("'; SELECT 1;--"));expect(literal.status()).toBe(200);
 expect(JSON.stringify(all)).not.toContain('postgresql://');
});

test('Research journal boxes open filtered publications and reset on reload',async({page})=>{
 await page.goto('/');await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Research',exact:true}).click();await expect(page).toHaveURL(/\/research$/);
 await expect(page.locator('.journal-card')).toHaveCount(6);await page.screenshot({path:'test-results/library-desktop.png'});
 const sample=papers.find(p=>p.publication_year===2022&&p.publication_month===3)!;const journal=data.journals.find(j=>j.id===sample.journal_id)!;
 const latestJournal=papers.filter(p=>p.journal_id===journal.id&&p.publication_month!==null).sort((a,b)=>b.publication_year-a.publication_year||b.publication_month!-a.publication_month!)[0];
 await page.getByRole('button',{name:`Explore ${journal.name}`,exact:true}).click();await expect(page.getByRole('heading',{name:journal.name,exact:true})).toBeVisible();
 await expect(page.getByRole('combobox',{name:'Research year'})).toHaveValue('');await expect(page.getByRole('combobox',{name:'Research month'})).toHaveValue('');await expect(page.locator('.library-article').first()).toBeVisible();
 await page.getByRole('button',{name:'Reset filters',exact:true}).click();await expect(page.locator('.library-results')).toContainText(`${papers.filter(p=>p.journal_id===journal.id).length} publications`);await expect(page.locator('.library-article')).toHaveCount(20);await page.screenshot({path:'test-results/library-list-desktop.png'});
 await page.getByRole('combobox',{name:'Research year'}).selectOption('2022');await page.getByRole('combobox',{name:'Research month'}).selectOption('3');
 const count=papers.filter(p=>p.publication_year===2022&&p.publication_month===3&&p.journal_id===sample.journal_id).length;await expect(page.locator('.library-results')).toContainText(`${count} publications`);
 await page.getByRole('searchbox',{name:'Search research'}).fill('zzzz-no-publication-match-zzzz');await expect(page.getByRole('heading',{name:'No matching research'})).toBeVisible();
 await page.reload();await expect(page.locator('.journal-card')).toHaveCount(6);await expect(page.getByRole('searchbox',{name:'Search research'})).toHaveCount(0);
});

test('a research paper links to its real faculty profile and returns to Research',async({page})=>{
 const sample=papers.find(p=>p.faculty_links.length>0&&p.title.length<180)!;const person=sample.faculty_links[0];
 await page.goto('/research');await page.getByRole('button',{name:'Browse all research',exact:true}).click();await page.getByRole('button',{name:'Reset filters',exact:true}).click();await page.getByRole('searchbox',{name:'Search research'}).fill(sample.title);
 const article=page.locator('.library-article').filter({has:page.getByRole('link',{name:sample.title,exact:true})});await expect(article).toBeVisible();
 await expect(article.getByRole('link',{name:sample.title,exact:true})).toHaveAttribute('target','_blank');
 await article.locator('.faculty-card').filter({has:page.getByRole('heading',{name:person.name,exact:true})}).click();await expect(page).toHaveURL(new RegExp(`/faculty/${person.faculty_id}`));await expect(page.locator('.faculty-page').getByRole('heading',{name:person.name,exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Back to results',exact:true}).click();await expect(page).toHaveURL(/\/research$/);await expect(page.locator('.journal-card')).toHaveCount(6);
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Faculty',exact:true}).click();await expect(page.getByRole('button',{name:'By University',exact:true})).toBeVisible();await page.getByRole('button',{name:'By Name / Keyword',exact:true}).click();await expect(page.getByRole('textbox',{name:'Search faculty',exact:true})).toBeVisible();
});

test('Research keeps its width while journals and publications load',async({page})=>{
 let showJournals!:()=>void;const journalGate=new Promise<void>(resolve=>{showJournals=resolve;});
 await page.route('**/api/research/options',async route=>{const response=await route.fetch();await journalGate;await route.fulfill({response});});
 await page.goto('/research');await expect(page.getByText('Loading journals…',{exact:true})).toBeVisible();const before=await page.locator('.research-browser').boundingBox();
 showJournals();await expect(page.locator('.journal-card')).toHaveCount(6);const loaded=await page.locator('.research-browser').boundingBox();expect(Math.abs(before!.width-loaded!.width)).toBeLessThan(1);expect(Math.abs(before!.x-loaded!.x)).toBeLessThan(1);
 let showPapers!:()=>void;const paperGate=new Promise<void>(resolve=>{showPapers=resolve;});
 await page.route('**/api/research?*',async route=>{const response=await route.fetch();await paperGate;await route.fulfill({response});});
 await page.locator('.journal-card').first().click();await expect(page.getByLabel('Loading publications',{exact:true})).toBeVisible();const pending=await page.locator('.research-browser').boundingBox();
 showPapers();await expect(page.locator('.library-article').first()).toBeVisible();const after=await page.locator('.research-browser').boundingBox();expect(Math.abs(pending!.width-after!.width)).toBeLessThan(1);expect(Math.abs(pending!.x-after!.x)).toBeLessThan(1);
});


test('OpenAlex keyword IDs filter all journals, intersect dates and journal, and combine with OR',async({request})=>{
 const sample=papers.find(p=>p.keywords.length>=2&&p.publication_month!==null)!;
 const ids=sample.keywords.slice(0,2).map(k=>k.id);
 const params=new URLSearchParams();ids.forEach(id=>params.append('keyword',id));
 const result=await (await request.get(`/api/research?${params}`)).json();
 expect(result.total).toBe(papers.filter(p=>p.keywords.some(k=>ids.includes(k.id))).length);
 expect(result.items.every((p:{keywords:{id:string}[]})=>p.keywords.some(k=>ids.includes(k.id)))).toBeTruthy();
 params.set('journal',sample.journal_id);params.set('year',String(sample.publication_year));params.set('month',String(sample.publication_month));
 const scoped=papers.filter(p=>p.journal_id===sample.journal_id&&p.publication_year===sample.publication_year&&p.publication_month===sample.publication_month);
 const filtered=await (await request.get(`/api/research?${params}`)).json();
 expect(filtered.total).toBe(scoped.filter(p=>p.keywords.some(k=>ids.includes(k.id))).length);
 for(const facet of filtered.keywords){expect(facet.count).toBe(scoped.filter(p=>p.keywords.some(k=>k.id===facet.id)).length);}
 const invalid=await request.get('/api/research?keyword=invalid');expect(invalid.status()).toBe(400);
 const unknown=await (await request.get('/api/research?keyword='+encodeURIComponent('https://openalex.org/keywords/nonexistent-keyword-zzzz'))).json();expect(unknown.total).toBe(0);expect(unknown.keywords.length).toBeGreaterThan(0);
});

test('keyword picker and paper keywords filter Research, with removable chips and journal reset',async({page})=>{
 await page.goto('/research');await page.getByRole('button',{name:'Browse all research',exact:true}).click();
 await expect(page.locator('.library-article').first()).toBeVisible();
 await page.locator('.research-keyword-picker summary').click();
 await page.getByRole('searchbox',{name:'Find research keywords'}).fill('advertising');
 const option=page.locator('.research-keyword-options label').first();await expect(option).toBeVisible();
 const name=(await option.locator('span').innerText()).trim();
 await option.getByRole('checkbox').check();await expect(page.getByRole('button',{name:`Remove keyword ${name}`,exact:true})).toBeVisible();
 await expect(page.locator('.library-article').first()).toBeVisible();
 await page.locator('.research-keyword-picker summary').click();
 await page.getByRole('button',{name:`Remove keyword ${name}`,exact:true}).click();await expect(page.locator('.research-selected-keywords button')).toHaveCount(0);
 await expect(page.locator('.library-article').first()).toBeVisible();
 const paperKeyword=page.locator('.library-article .paper-keyword').first();const paperKeywordName=(await paperKeyword.innerText()).trim();await paperKeyword.click();
 await expect(page.getByRole('button',{name:`Remove keyword ${paperKeywordName}`,exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Reset filters',exact:true}).click();await expect(page.locator('.research-selected-keywords button')).toHaveCount(0);
 await page.getByRole('button',{name:'Journals',exact:true}).click();await page.locator('.journal-card').first().click();await expect(page.locator('.library-article').first()).toBeVisible();
 await expect(page.locator('.research-selected-keywords button')).toHaveCount(0);
 await page.locator('.research-keyword-picker summary').click();await page.locator('.research-keyword-options input[type=checkbox]').first().check();
 await expect(page.locator('.research-selected-keywords button')).toHaveCount(1);await expect(page.locator('.library-article').first()).toBeVisible();
 await page.screenshot({path:'test-results/research-keyword-filter.png'});
});
