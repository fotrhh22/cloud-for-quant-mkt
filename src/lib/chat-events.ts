// Shared streaming decoder: handle UTF-8 and SSE frames split across packets.
export async function* readSse(body:ReadableStream<Uint8Array>){
 const reader=body.getReader();const decoder=new TextDecoder();let buffer='';
 const data=(frame:string)=>frame.split(/\r?\n/).filter(line=>line.startsWith('data:')).map(line=>line.slice(5).trimStart()).join('\n');
 try{
  while(true){
   const {value,done}=await reader.read();buffer+=done?decoder.decode():decoder.decode(value,{stream:true});
   let boundary:RegExpExecArray|null;
   while((boundary=/\r?\n\r?\n/.exec(buffer))){const frame=buffer.slice(0,boundary.index);buffer=buffer.slice(boundary.index+boundary[0].length);const text=data(frame);if(text)yield text;}
   if(buffer.length>250000)throw new Error('Stream frame too large');
   if(done){const text=data(buffer);if(text)yield text;break;}
  }
 }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
}
// Extract only the answer string while its surrounding JSON is still arriving.
// Incomplete escapes are held until the next delta; final JSON is validated later.
export function partialAnswer(json:string){
 const match=/(?:^|[,{])\s*"answer"\s*:\s*"/.exec(json);if(!match)return '';
 const start=match.index+match[0].length;let end=start;
 for(let i=start;i<json.length;i++){
  if(json[i]==='"')break;
  if(json[i]==='\\'){
   if(i+1>=json.length)break;
   if(json[i+1]==='u'){if(i+5>=json.length)break;i+=5;}else i++;
  }
  end=i+1;
 }
 try{return JSON.parse('"'+json.slice(start,end)+'"') as string;}catch{return '';}
}
