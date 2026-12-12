import type { Page } from '@playwright/test';
// Browser regression tests never invoke paid models or use server API keys.
export async function mockChat(page:Page,faculty:{id:string;name:string}[]){
 await page.route('**/api/chat',async route=>{
  if(route.request().method()==='GET'){await route.fulfill({json:{defaultAvailable:true,defaultModel:'test-model'}});return;}
  const body=route.request().postDataJSON();const question=body.messages.at(-1).content.toLowerCase();
  const people=faculty.filter(f=>question.includes(f.name.toLowerCase()));
  await route.fulfill({json:{text:people.length?'Matching faculty from the full directory.':'The directory includes 331 faculty.',facultyIds:people.map(f=>f.id),papers:[],provider:'gemini',model:'test-model'}});
 });
}
