const { resolve } = require('node:path');
const { appendFileSync, readFileSync } = require('node:fs');
const { parseEnv } = require('node:util');
const env = Object.assign({}, ...['.env','.env.local'].map(file=>{
  try { return parseEnv(readFileSync(file,'utf8')); } catch { return {}; }
}), process.env);
process.env.DATABASE_URL = env.DATABASE_URL || '';
module.exports = class Copilot {
  id(){ return 'copilot-gemini'; }
  async callApi(prompt){
    const {runResearchAgent,createAgentModel}=await import(resolve('.next/chat-tests/lib/chat-agent.mjs'));
    const {ChatDiagnostics,chatFailure}=await import(resolve('.next/chat-tests/lib/chat-diagnostics.mjs'));
    const events=[];
    const diagnostics=new ChatDiagnostics('gemini', e=>events.push(e));
    const start=performance.now();
    const model=env.GEMINI_CHAT_MODEL || 'gemini-3.1-flash-lite';
    const connection={provider:'gemini',model,apiKey:env.GEMINI_API_KEY};
    const monitoredFetch=async (url,init)=>{
      const response=await fetch(url,init);
      if(response.status===429){
        const body=await response.clone().json().catch(()=>null);
        for(const item of body?.error?.details??[]){
          for(const v of item.violations??[])events.push({event:'quota',id:v.quotaId,model:v.quotaDimensions?.model,limit:v.quotaValue});
          if(item.retryDelay)events.push({event:'retry_delay',delay:item.retryDelay});
        }
      }
      return response;
    };
    const save=data=>appendFileSync(`.next/copilot-runs-${process.env.COPILOT_RUN_ID||"manual"}.jsonl`,JSON.stringify({prompt,model,ms:Math.round(performance.now()-start),events,...data})+'\n');
    try{
      const answer=await runResearchAgent({connection,model:createAgentModel(connection,monitoredFetch,diagnostics,undefined,false),
        siteDefault:false,diagnostics,conversation:[{role:'user',content:prompt}],emit:()=>{}});
      diagnostics.success();
      save({answer});
      return {output:answer.text,metadata:{...answer.timing,links:answer.papers.length,faculty:answer.facultyIds.length}};
    } catch(e){
      diagnostics.failure(chatFailure(e,{stage:diagnostics.snapshot().stage}));
      const error=e.details?.code||e.name;
      save({error,status:e.status});
      return {error};
    }
  }
};
