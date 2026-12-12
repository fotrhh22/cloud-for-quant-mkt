import type { Provider } from './chat-provider';
export type JsonSchema=Record<string,unknown>;
const strings={type:'array',items:{type:'string'}};
export const PLAN_SCHEMA:JsonSchema={type:'object',properties:{faculty_queries:strings,research_queries:strings,related_queries:strings,kind:{type:'string',enum:['bio','research','recommendations','counts']},from_date:{type:['string','null']},to_date:{type:['string','null']}},required:['faculty_queries','research_queries','related_queries','kind','from_date','to_date'],additionalProperties:false};
export const ANSWER_SCHEMA:JsonSchema={type:'object',properties:{answer:{type:'string'},faculty_ids:strings,paper_ids:strings},required:['answer','faculty_ids','paper_ids'],additionalProperties:false};
export function jsonOutput(provider:Provider,schema?:JsonSchema){
 if(!schema)return {};
 if(provider==='claude')return{output_config:{format:{type:'json_schema',schema}}};
 if(provider==='openai')return{text:{format:{type:'json_schema',name:'chat_response',strict:true,schema}}};
 return {};
}
