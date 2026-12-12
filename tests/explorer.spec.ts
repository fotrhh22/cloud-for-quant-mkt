import { test, expect } from '@playwright/test';
import { mockChat } from './chat-mock';
import { readFileSync, existsSync } from 'node:fs';
type CatalogFaculty={id:string;name:string;university_id:string;rank:string;assets:{cv:{url:string}|null;personal_website:{url:string}|null};keywords:{id:string;name:string;count:number}[];research_works:{id:string;openalex_keywords?:{id:string;display_name:string}[]}[]};
const catalog=JSON.parse(readFileSync('data/faculty_catalog.json','utf8')) as {faculty:CatalogFaculty[]};
const chicago=catalog.faculty.filter(f=>f.university_id==='u1');
const compiani=catalog.faculty.find(f=>f.name==='Giovanni Compiani')!;
test.beforeEach(async({page})=>{
 await mockChat(page,catalog.faculty);
 await page.route('**/*',route=>route.request().resourceType()==='image'&&!new URL(route.request().url()).hostname.match(/^(127\.0\.0\.1|localhost)$/)?route.abort():route.continue());
});
test('Neon API returns the real catalog and source-backed assets',async({request})=>{
 const response=await request.get('/api/directory');expect(response.status()).toBe(200);
 const data=await response.json();expect(data.universities).toHaveLength(35);expect(data.faculty).toHaveLength(331);
 const person=data.faculty.find((f:{id:string})=>f.id===compiani.id);
 expect(person.name).toBe('Giovanni Compiani');expect(person.cvUrl).toBe(compiani.assets.cv!.url);expect(person.assets.cv.sources.length).toBeGreaterThan(0);
 expect(person.researchCount).toBe(compiani.research_works.length);expect(person.papers).toHaveLength(0);
 const researchResponse=await request.get(`/api/faculty/${compiani.id}/research`);expect(researchResponse.status()).toBe(200);const research=await researchResponse.json();expect(research.papers).toHaveLength(compiani.research_works.length);expect(research.papers.every((p:{type:string})=>p.type==='Published')).toBeTruthy();
 expect(data.faculty.every((f:{summary:string|null;papers:{type:string}[]})=>f.summary===null&&f.papers.every(p=>p.type==='Published'))).toBeTruthy();
 expect(JSON.stringify(data)).not.toContain('postgresql://');
});
test('university selection, real name search and profile links',async({page})=>{
 await page.goto('/');await expect(page.locator('.university-card')).toHaveCount(35);
 await page.getByRole('button',{name:'Explore University of Chicago',exact:true}).click();await expect(page.locator('.faculty-card')).toHaveCount(chicago.length);
 await page.getByRole('textbox',{name:'Search faculty',exact:true}).fill('Giovanni');await expect(page.locator('.faculty-card')).toHaveCount(1);
 await page.locator('.faculty-card').click();await expect(page.locator('.faculty-page')).toBeVisible();
 await expect(page.locator('.faculty-page').getByRole('heading',{name:'Giovanni Compiani',exact:true})).toBeVisible();
 await expect(page.getByRole('heading',{name:'Education',exact:true})).toHaveCount(0);await expect(page.getByRole('heading',{name:'Research',exact:true})).toBeVisible();await expect(page.locator('.publication-entry')).toHaveCount(compiani.research_works.length);
 await expect(page.getByRole('link',{name:'CV',exact:true})).toHaveAttribute('href',compiani.assets.cv!.url);
 await expect(page.getByRole('link',{name:'Personal website',exact:true})).toHaveAttribute('href',compiani.assets.personal_website!.url);
 await expect(page.getByRole('heading',{name:'Profile & links',exact:true})).toHaveCount(0);await expect(page.getByRole('button',{name:'Ask about this professor',exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:'Back to results',exact:true}).click();await expect(page.locator('.faculty-page')).toHaveCount(0);await expect(page.getByRole('textbox',{name:'Search faculty',exact:true})).toHaveValue('');
});
test('global rank filtering uses real faculty and resets safely',async({page})=>{
 await page.goto('/?mode=keyword');await expect(page.locator('.faculty-card')).toHaveCount(331);
 await page.locator('summary').filter({hasText:'Rank'}).click();await page.getByRole('group',{name:'Rank',exact:true}).getByLabel('Associate Professor',{exact:true}).check();
 await expect(page.locator('.faculty-card')).toHaveCount(catalog.faculty.filter(f=>f.rank==='associate').length);await page.locator('summary').filter({hasText:'Rank'}).click();
 await page.getByRole('button',{name:'Clear filters',exact:true}).click();await expect(page.locator('.faculty-card')).toHaveCount(331);
 await page.getByRole('textbox',{name:'Search faculty',exact:true}).fill('절대매칭안됨');await expect(page.getByRole('heading',{name:'No matching faculty'})).toBeVisible();
});
test('global directory assistant and browser back preserve navigation',async({page})=>{
 await page.goto('/?university=u2');await expect(page.locator('.faculty-card').first()).toBeVisible();await expect(page.locator('.chat-launcher')).toHaveCount(0);await page.getByRole('button',{name:'AI Agent',exact:true}).click();await expect(page).toHaveURL(/\/agent$/);await expect(page.getByRole('region',{name:'AI Agent',exact:true})).toBeVisible();await expect(page.getByRole('navigation',{name:'Faculty browsing'})).toHaveCount(0);
 await page.getByRole('textbox',{name:'Ask about faculty or research'}).fill('Giovanni Compiani');await page.getByRole('button',{name:'Send question'}).click();await expect(page.locator('.chat-result')).toHaveCount(1);
 await page.locator('.chat-result>button').click();await expect(page.locator('.faculty-page')).toBeVisible();
 await expect(page.getByRole('button',{name:'Ask about this professor'})).toHaveCount(0);await page.getByRole('button',{name:'Back to results'}).click();
 await expect(page).toHaveURL(/\/agent$/);await expect(page.locator('.chat-result')).toHaveCount(1);await page.getByRole('button',{name:'Faculty',exact:true}).click();await page.getByRole('button',{name:'By Name / Keyword',exact:true}).click();
 await page.locator('.faculty-card').first().click();await expect(page.locator('.faculty-page')).toBeVisible();await page.goBack();await expect(page.locator('.faculty-page')).toHaveCount(0);
});

test('raw keyword counts, filtering and publication keywords stay connected',async({page,request})=>{
 const keyword=compiani.keywords[0];expect(keyword).toBeTruthy();
 const response=await request.get('/api/directory');const data=await response.json();const person=data.faculty.find((f:{id:string})=>f.id===compiani.id);
 expect(person.keywords).toEqual(compiani.keywords);expect(person).not.toHaveProperty('methods');expect(person).not.toHaveProperty('topics');
 const research=await (await request.get(`/api/faculty/${compiani.id}/research`)).json();
 const paper=compiani.research_works[0];const expected=Array.from(new Map((paper.openalex_keywords??[]).map(k=>[k.id,{id:k.id,name:k.display_name}])).values());
 expect(research.papers[0].keywords).toEqual(expected);
 await page.goto('/?mode=keyword');await page.getByRole('textbox',{name:'Search faculty',exact:true}).fill('Giovanni Compiani');
 await expect(page.locator('.faculty-card .card-tags')).toHaveCount(0);
 await page.locator('.faculty-card').click();await expect(page.getByRole('heading',{name:'Keywords',exact:true})).toHaveCount(0);
 await expect(page.locator('.keyword-count-tag')).toHaveCount(0);
 await expect(page.locator('.publication-keywords').first()).toBeVisible();
 if(expected.length){await expect(page.locator('.publication-keywords').first()).toContainText(expected[0].name);await page.locator('.publication-keywords').first().getByRole('button',{name:expected[0].name,exact:true}).click();await expect(page.locator('.faculty-page')).toHaveCount(0);await expect(page.locator('.faculty-card')).toHaveCount(catalog.faculty.filter(f=>f.keywords.some(k=>k.id===expected[0].id)).length);}
 else await page.getByRole('button',{name:'Back to results'}).click();
 await page.reload();await expect(page.locator('.faculty-card')).toHaveCount(331);await expect(page.locator('.active-filters')).toHaveCount(0);
 await page.goto('/?mode=keyword');await page.locator('summary').filter({hasText:'Keywords'}).click();await page.getByRole('textbox',{name:'Search keywords',exact:true}).fill(keyword.name);
 await page.getByRole('group',{name:'Keywords',exact:true}).getByRole('checkbox',{name:keyword.name,exact:true}).check();
 await expect(page.locator('.faculty-card')).toHaveCount(catalog.faculty.filter(f=>f.keywords.some(k=>k.id===keyword.id)).length);
 await expect(page.getByText('Methodology',{exact:true})).toHaveCount(0);
});

test('no aggregate keywords, bounded research scroll and global assistant scope',async({page})=>{
 const person=catalog.faculty.find(f=>f.name==='Jean-Pierre Dube')!;
 await page.goto(`/?university=u1&faculty=${person.id}`);await expect(page.locator('.publication-keywords').first()).toBeVisible();
 await expect(page.locator('.profile-keywords')).toHaveCount(0);await expect(page.locator('.keyword-count-tag')).toHaveCount(0);
 await expect(page.locator('.publication-entry')).toHaveCount(person.research_works.length);
 const region=page.getByRole('region',{name:'Published research list'});expect(await region.evaluate(el=>el.clientHeight)).toBeLessThanOrEqual(562);expect(await region.evaluate(el=>el.scrollHeight>el.clientHeight)).toBeTruthy();
 expect(await page.locator('.research-header').evaluate(el=>getComputedStyle(el).borderBottomStyle)).toBe('solid');
 await page.screenshot({path:'test-results/research-desktop.png'});
 await region.evaluate(el=>el.scrollTop=el.scrollHeight);expect(await region.evaluate(el=>el.scrollTop)).toBeGreaterThan(0);
 await page.getByRole('button',{name:'Back to results'}).click();await page.getByRole('button',{name:'AI Agent',exact:true}).click();await expect(page.locator('.chat-context')).toHaveCount(0);
 await page.getByRole('textbox',{name:'Ask about faculty or research'}).fill('Anna Tuchman');await page.getByRole('button',{name:'Send question'}).click();await expect(page.locator('.chat-result')).toHaveCount(1);await expect(page.locator('.chat-result')).toContainText('Anna Tuchman');
});


test('grounded biography appears above research on a shareable faculty page',async({page,request})=>{
 const response=await request.get(`/api/faculty/${compiani.id}/profile`);expect(response.status()).toBe(200);const detail=await response.json();
 expect(detail.bio.textEn.length).toBeGreaterThan(50);expect(detail.bio.textKo.length).toBeGreaterThan(50);expect(detail.bio.sources.length).toBeGreaterThan(0);
 expect(JSON.stringify(detail)).not.toContain('GEMINI_API_KEY');
 await page.goto('/?university=u1');await page.getByRole('textbox',{name:'Search faculty',exact:true}).fill('Giovanni');await page.locator('.faculty-card').click();
 await expect(page).toHaveURL(new RegExp(`/faculty/${compiani.id}`));await expect(page.getByRole('dialog')).toHaveCount(0);
 await expect(page.locator('.bio-text')).toHaveText(detail.bio.textEn);
 expect(await page.locator('.bio-section').evaluate(el=>!!(el.compareDocumentPosition(document.querySelector('.publication-section')!)&Node.DOCUMENT_POSITION_FOLLOWING))).toBeTruthy();
 await expect(page.getByRole('group',{name:'Biography language'})).toHaveCount(0);
 const profileUrl=page.url();await page.getByRole('button',{name:'Back to results',exact:true}).click();await expect(page.getByRole('textbox',{name:'Search faculty',exact:true})).toHaveValue('');
 await page.getByRole('button',{name:'Go forward',exact:true}).click();await expect(page.locator('.faculty-page')).toBeVisible();
 await page.goto(profileUrl);await expect(page.getByRole('heading',{name:'Giovanni Compiani',exact:true})).toBeVisible();await expect(page.locator('.bio-text')).toHaveText(detail.bio.textEn);
 await page.getByRole('button',{name:'Back to results',exact:true}).click();await expect(page.getByRole('textbox',{name:'Search faculty',exact:true})).toHaveValue('');
 const bad=await request.get('/api/faculty/not-a-uuid/profile');expect(bad.status()).toBe(400);
 const missing=catalog.faculty.find(f=>!existsSync(`data/faculty_profiles/${f.id}/profile-bio.json`))!;
 const missingResponse=await request.get(`/api/faculty/${missing.id}/profile`);expect(missingResponse.status()).toBe(200);expect((await missingResponse.json()).bio).toBeNull();
 await page.goto(`/faculty/${missing.id}`);await expect(page.locator('.faculty-page')).toBeVisible();await expect(page.locator('.bio-section')).toHaveCount(0);await expect(page.getByRole('heading',{name:'Research',exact:true})).toBeVisible();
});


test('AI Agent is a direct page and preserves its conversation across tab changes',async({page})=>{
 await page.goto('/agent');await expect(page.getByRole('region',{name:'AI Agent',exact:true})).toBeVisible();await expect(page.locator('.chat-launcher,.chat-panel')).toHaveCount(0);
 await page.getByRole('textbox',{name:'Ask about faculty or research'}).fill('How many faculty are listed?');await page.getByRole('button',{name:'Send question'}).click();await expect(page.getByRole('log')).toContainText('331');
 await page.getByRole('button',{name:'Research',exact:true}).click();await expect(page.locator('.journal-card')).toHaveCount(6);
 await page.getByRole('button',{name:'AI Agent',exact:true}).click();await expect(page.getByRole('log')).toContainText('331');
 await page.getByRole('button',{name:'Clear chat',exact:true}).click();await expect(page.locator('.chat-message')).toHaveCount(1);
 await page.reload();await expect(page).toHaveURL(/\/agent$/);await expect(page.getByRole('region',{name:'AI Agent',exact:true})).toBeVisible();await page.screenshot({path:'test-results/agent-desktop.png'});
});
