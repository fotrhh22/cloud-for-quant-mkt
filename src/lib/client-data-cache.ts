// Tab memory only; independent of navigation/filter state. Public GETs only.
type Entry={value:unknown;expires:number;size:number};
const entries=new Map<string,Entry>();const pending=new Map<string,Promise<unknown>>();
const MAX_ENTRIES=80,MAX_BYTES=12_000_000;
export function peekPublicData<T>(url:string):T|undefined{const e=entries.get(url);if(e&&e.expires>Date.now())return e.value as T;entries.delete(url);}
export async function publicData<T>(url:string,ttl=300_000):Promise<T>{
 if(!/^\/api\/(directory(?:[/?]|$)|faculty\/|research(?:[/?]|$)|labs(?:[/?]|$))/.test(url))throw new Error('Only public directory data can be cached');
 const hit=peekPublicData<T>(url);if(hit!==undefined)return hit;
 const running=pending.get(url);if(running)return running as Promise<T>;
 const task=(async()=>{
  const response=await fetch(url);if(!response.ok)throw new Error(response.status===404?'Not found':'Could not load data');
  const text=await response.text();const value=JSON.parse(text);
  entries.delete(url);entries.set(url,{value,expires:Date.now()+ttl,size:text.length});
  let bytes=0;for(const e of entries.values())bytes+=e.size;
  while(entries.size>MAX_ENTRIES||bytes>MAX_BYTES){const key=entries.keys().next().value!;bytes-=entries.get(key)!.size;entries.delete(key);}
  return value;
 })();pending.set(url,task);
 try{return await task;}finally{if(pending.get(url)===task)pending.delete(url);}
}
export function preloadPublicData(url:string){void publicData(url).catch(()=>{});}
