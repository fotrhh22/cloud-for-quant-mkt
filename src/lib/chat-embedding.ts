import {getCloudflareContext} from '@opennextjs/cloudflare';
import {EMBEDDING_MODEL,validVector,type Retrieval} from './chat-search-index';

type Embed = (question:string)=>Promise<unknown>;
type Binding = {run(model:string,input:{text:string[]},options:{gateway:{id:string;skipCache:true;collectLog:false;requestTimeoutMs:number}}):Promise<{data:number[][]}>};
const timeoutMs=2500;

async function workersEmbedding(question:string){
  const {AI}=getCloudflareContext().env as unknown as {AI?:Binding};
  const id=process.env.CF_AI_GATEWAY_ID?.trim();
  if(!AI||!id)throw new Error('Missing AI binding or gateway');
  const result=await AI.run(EMBEDDING_MODEL,{text:[question]},
    {gateway:{id,skipCache:true,collectLog:false,requestTimeoutMs:timeoutMs}});
  return result.data[0];
}

// Lazily share one embedding across concurrent searches in this conversation turn only.
export function turnRetrieval(question:string, embed:Embed=workersEmbedding){
  const mode=process.env.COPILOT_SEARCH_MODE||'coverage';
  let pending:Promise<Retrieval|undefined>|undefined;
  async function load():Promise<Retrieval|undefined>{
    let timer:ReturnType<typeof setTimeout>|undefined;
    try{
      const vector=await Promise.race([embed(question),new Promise<null>(resolve=>{
        timer=setTimeout(()=>resolve(null),timeoutMs);
      })]);
      if(validVector(vector) && (mode==='rrf'||mode==='linear'||mode==='coverage'))return {mode,vector};
    }catch{
      // Never pass the provider's error payload or question into logs.
    }finally{
      clearTimeout(timer);
    }
    console.warn('copilot_embedding_unavailable', {fallback:'keyword'});
    return undefined;
  }
  return (queries:string[])=>{
    if(process.env.COPILOT_SEARCH_INDEX==='0'||!['rrf','linear','coverage'].includes(process.env.COPILOT_SEARCH_MODE||'coverage')||
       !queries.length||!question.trim())return undefined;
    return pending??=load();
  };
}
