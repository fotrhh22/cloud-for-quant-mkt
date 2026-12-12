import { test, expect } from '@playwright/test';
import { mockChat } from './chat-mock';
import { readFileSync } from 'node:fs';
const catalog=JSON.parse(readFileSync('data/faculty_catalog.json','utf8')) as {faculty:{id:string;name:string;university_id:string;rank:string}[]};
test.beforeEach(async({page})=>{await mockChat(page,catalog.faculty);});
test('mobile real profiles, filters and chat fit the viewport',async({page})=>{
 await page.route('**/*',route=>route.request().resourceType()==='image'&&!new URL(route.request().url()).hostname.match(/^(127\.0\.0\.1|localhost)$/)?route.abort():route.continue());
 await page.goto('/?university=u1');await page.getByRole('button',{name:'Filters',exact:true}).click();await page.locator('summary').filter({hasText:'Rank'}).click();
 await page.getByRole('group',{name:'Rank',exact:true}).getByLabel('Associate Professor',{exact:true}).check();
 await expect(page.locator('.faculty-card')).toHaveCount(catalog.faculty.filter(f=>f.university_id==='u1'&&f.rank==='associate').length);
 await page.locator('summary').filter({hasText:'Rank'}).click();await page.locator('.faculty-card').first().click();await expect(page.locator('.faculty-page')).toBeVisible();await expect(page.locator('.publication-keywords').first()).toBeVisible();expect(await page.locator('.faculty-page').evaluate(el=>el.scrollWidth<=el.clientWidth)).toBeTruthy();await expect(page.getByRole('button',{name:'Ask about this professor'})).toHaveCount(0);await page.getByRole('button',{name:'Back to results'}).click();await page.getByRole('button',{name:'AI Agent',exact:true}).click();await expect(page).toHaveURL(/\/agent$/);
 await expect(page.getByRole('region',{name:'AI Agent',exact:true})).toBeVisible();
 await page.getByRole('textbox',{name:'Ask about faculty or research'}).fill('Giovanni Compiani');await page.getByRole('button',{name:'Send question'}).click();await expect(page.locator('.chat-result')).toHaveCount(1);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();
});

test('mobile research list scrolls internally and paper keywords expand',async({page})=>{
 await page.route('**/*',route=>route.request().resourceType()==='image'&&!new URL(route.request().url()).hostname.match(/^(127\.0\.0\.1|localhost)$/)?route.abort():route.continue());
 await page.goto('/?university=u1&faculty=859fdff8-ba1a-5bdc-9407-da29aaeda8ac');await expect(page.locator('.publication-keywords').first()).toBeVisible();
 await expect(page.locator('.profile-keywords')).toHaveCount(0);const region=page.getByRole('region',{name:'Published research list'});expect(await region.evaluate(el=>el.clientHeight)).toBeLessThanOrEqual(510);expect(await region.evaluate(el=>el.scrollHeight>el.clientHeight)).toBeTruthy();
 expect(await page.locator('.faculty-page').evaluate(el=>el.scrollWidth<=el.clientWidth)).toBeTruthy();
 await page.screenshot({path:'test-results/research-mobile.png'});
 const more=page.locator('.paper-keyword-more').first();await more.click();await expect(more).toHaveText('Show less');
});

test('mobile journal boxes, filters and publications fit the viewport',async({page})=>{
 await page.route('**/*',route=>route.request().resourceType()==='image'&&!new URL(route.request().url()).hostname.match(/^(127\.0\.0\.1|localhost)$/)?route.abort():route.continue());
 await page.goto('/research');await expect(page.locator('.journal-card')).toHaveCount(6);await page.screenshot({path:'test-results/library-mobile.png'});
 await page.locator('.journal-card').first().click();await expect(page.locator('.library-article').first()).toBeVisible();
 await expect(page.getByRole('combobox',{name:'Research month'})).toBeVisible();await page.getByRole('button',{name:'Reset filters',exact:true}).click();await expect(page.locator('.library-article')).toHaveCount(20);
 await page.locator('.research-keyword-picker summary').click();await expect(page.locator('.research-keyword-options label').first()).toBeVisible();expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();await page.screenshot({path:'test-results/library-list-mobile.png'});await page.locator('.research-keyword-picker summary').click();
 await page.getByRole('button',{name:'Journals',exact:true}).click();await expect(page.locator('.journal-card')).toHaveCount(6);
 await page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Faculty',exact:true}).click();await expect(page.locator('.university-card')).toHaveCount(35);
});


test('mobile home is compact and AI Agent has no floating drawer',async({page})=>{
 await page.goto('/');await expect(page.locator('.university-card')).toHaveCount(35);await expect(page.locator('.chat-launcher')).toHaveCount(0);
 const nav=page.getByRole('navigation',{name:'Main navigation'});await expect(nav.getByRole('button')).toHaveCount(3);
 const third=await page.locator('.university-card').nth(2).boundingBox();expect(third!.y+third!.height).toBeLessThan(740);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();await page.screenshot({path:'test-results/compact-mobile-home.png'});
 await nav.getByRole('button',{name:'AI Agent',exact:true}).click();await expect(page.locator('.agent-page')).toBeVisible();await expect(page.locator('.chat-panel,.chat-launcher')).toHaveCount(0);await expect(page.getByRole('navigation',{name:'Faculty browsing'})).toHaveCount(0);
 expect(await page.evaluate(()=>document.activeElement?.tagName)).not.toBe('TEXTAREA');
 await expect(page.locator('.brand')).toBeInViewport();await expect(page.getByRole('navigation',{name:'Main navigation'}).getByRole('button',{name:'Research',exact:true})).toBeInViewport();await expect.poll(()=>page.evaluate(()=>window.scrollY)).toBe(0);
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBeTruthy();await page.screenshot({path:'test-results/agent-mobile.png'});
});
