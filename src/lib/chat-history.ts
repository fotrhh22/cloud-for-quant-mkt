import type { ChatMessage } from './data';
// Failed/unfinished answers and their unanswered requests should not become
// evidence for later responses. Keep only the latest consecutive user request.
export function chatConversation(messages:ChatMessage[]){
 const result:{role:'user'|'assistant';content:string}[]=[];
 for(const message of messages){
  if(message.id==='welcome'||message.status==='error'||message.status==='streaming')continue;
  const sources=message.role==='assistant'&&message.papers?.length?'\nPrevious answer source identifiers (look up again before making new claims): '+JSON.stringify(message.papers.map(p=>({ref:p.ref,id:p.id,title:p.title}))):'';
  const item={role:message.role,content:(message.text+sources).slice(0,6000)};
  if(message.role==='user'&&result.at(-1)?.role==='user')result[result.length-1]=item;
  else result.push(item);
 }
 return result.slice(-9);
}
