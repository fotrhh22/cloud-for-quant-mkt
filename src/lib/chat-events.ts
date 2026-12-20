// Shared streaming decoder: handle UTF-8 and SSE frames split across packets.
export class ChatConnectionError extends Error{
 constructor(message='The connection to the research assistant was interrupted. Please try again.'){super(message);this.name='ChatConnectionError';}
}
export async function* readSse(body:ReadableStream<Uint8Array>){
 const reader=body.getReader();const decoder=new TextDecoder();let buffer='';
 const data=(frame:string)=>frame.split(/\r?\n/).filter(line=>line.startsWith('data:')).map(line=>line.slice(5).trimStart()).join('\n');
 try{
  while(true){
   let packet:ReadableStreamReadResult<Uint8Array>;
   try{packet=await reader.read();}catch{throw new ChatConnectionError();}
   const {value,done}=packet;buffer+=done?decoder.decode():decoder.decode(value,{stream:true});
   let boundary:RegExpExecArray|null;
   while((boundary=/\r?\n\r?\n/.exec(buffer))){const frame=buffer.slice(0,boundary.index);buffer=buffer.slice(boundary.index+boundary[0].length);const text=data(frame);if(text)yield text;}
   if(buffer.length>250000)throw new Error('Stream frame too large');
   if(done){const text=data(buffer);if(text)yield text;break;}
  }
 }finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
}
