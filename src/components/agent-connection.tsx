'use client';
import { useEffect, useRef, useState } from 'react';
import { ChevronDown, X } from 'lucide-react';
import { DEFAULT_GEMINI_MODEL } from '@/lib/chat-defaults';
import type { Provider } from '@/lib/chat-provider';
import type { ChatModel } from '@/lib/chat-models';
import { modelFamilies, familyModel } from '@/lib/chat-model-families';
export type AgentConnection={mode:'default'|'custom';provider:Provider;model:string;apiKey:string;availableModels?:ChatModel[]};
export const defaultAgentConnection:AgentConnection={mode:'default',provider:'gemini',model:DEFAULT_GEMINI_MODEL,apiKey:''};
export default function AgentConnectionSettings({value,onChange,defaultAvailable,defaultModel,disabled}:{value:AgentConnection;onChange:(v:AgentConnection)=>void;defaultAvailable:boolean|null;defaultModel:string;disabled:boolean}){
 const [showKey,setShowKey]=useState(false);
 const [models,setModels]=useState<ChatModel[]>([]);const [loading,setLoading]=useState(false);const [modelError,setModelError]=useState('');const [reload,setReload]=useState(0);
 const menu=useRef<HTMLDetailsElement>(null);const latest=useRef(value);latest.current=value;const change=useRef(onChange);change.current=onChange;
 function closeMenu(restoreFocus=false){if(menu.current)menu.current.open=false;setShowKey(false);if(restoreFocus)menu.current?.querySelector('summary')?.focus({preventScroll:true});}
 useEffect(()=>{
  const outside=(event:PointerEvent)=>{if(menu.current?.open&&!menu.current.contains(event.target as Node))closeMenu();};
  const escape=(event:KeyboardEvent)=>{if(event.key==='Escape'&&menu.current?.open){event.preventDefault();closeMenu(true);}};
  document.addEventListener('pointerdown',outside);document.addEventListener('keydown',escape);
  return()=>{document.removeEventListener('pointerdown',outside);document.removeEventListener('keydown',escape);};
 },[]);
 useEffect(()=>{
  setModels([]);setModelError('');
  if(value.mode!=='custom'||value.apiKey.trim().length<20){setLoading(false);return;}
  if(value.availableModels){setModels(value.availableModels);setLoading(false);return;}
  const controller=new AbortController();setLoading(true);
  // Wait for a pasted/edited key to settle. Keys are never query parameters.
  const timer=setTimeout(async()=>{
   try{
    const response=await fetch('/api/chat/models',{method:'POST',headers:{'Content-Type':'application/json'},signal:controller.signal,body:JSON.stringify({provider:value.provider,apiKey:value.apiKey.trim()})});
    const data=await response.json();if(!response.ok)throw new Error(data.error||'Could not load models.');
    if(controller.signal.aborted)return;
    setModels(data.models);setLoading(false);
    if(!data.models.length)setModelError('No compatible text models were returned for this key.');
    const current=latest.current;
    change.current({...current,availableModels:data.models,model:current.model&&data.models.some((m:ChatModel)=>familyModel(m.name)===current.model)?current.model:''});
   }catch(error){if(!controller.signal.aborted){setLoading(false);setModelError(error instanceof Error?error.message:'Could not load models.');change.current({...latest.current,model:''});}}
  },650);
  return()=>{clearTimeout(timer);controller.abort();};
 },[value.mode,value.provider,value.apiKey,reload]);
 const selectedName=modelFamilies[value.provider].find(name=>familyModel(name)===value.model)??'Choose a model';
 return <details ref={menu} className="agent-connection" onKeyDown={event=>{if(event.key==='Enter'&&event.target instanceof HTMLInputElement)event.preventDefault();}} onToggle={()=>{if(!menu.current?.open)setShowKey(false);}}>
  <summary aria-label="Connection settings" title="Connection settings"><span>{value.mode==='default'?'Default Gemini':selectedName||'Choose a model'}</span><ChevronDown size={13}/></summary>
  <div className="agent-connection-body" role="group" aria-label="Model connection settings">
   <div className="agent-menu-heading"><span>Connection settings</span><button type="button" aria-label="Close connection settings" onClick={()=>closeMenu(true)}><X size={15}/></button></div>
   <div className="agent-connection-modes" role="group" aria-label="AI connection">
    <button type="button" disabled={disabled} aria-pressed={value.mode==='default'} onClick={()=>{onChange({...value,mode:'default'});closeMenu(true);}}>Use default Gemini</button>
    <button type="button" disabled={disabled} aria-pressed={value.mode==='custom'} onClick={()=>onChange({...value,mode:'custom',model:value.model.startsWith('family:')?value.model:familyModel(modelFamilies[value.provider][0])})}>Connect your API key</button>
   </div>
   {value.mode==='default'?<p>{defaultAvailable===false?'Default Gemini is not available on this server yet. You can connect your own API key.':`Use the site's Gemini connection (${defaultModel}). No personal API key required.`}</p>:<>
    <label>Provider<select aria-label="AI provider" disabled={disabled} value={value.provider} onChange={e=>{setShowKey(false);onChange({...value,provider:e.target.value as Provider,model:familyModel(modelFamilies[e.target.value as Provider][0]),apiKey:'',availableModels:undefined});}}><option value="gemini">Gemini</option><option value="openai">OpenAI</option><option value="claude">Claude</option></select></label>
    <label className="agent-key-label">API key<div><input type={showKey?'text':'password'} aria-label="Your API key" disabled={disabled} autoComplete="off" spellCheck={false} autoCapitalize="none" value={value.apiKey} maxLength={4096} onChange={e=>onChange({...value,apiKey:e.target.value,availableModels:undefined})}/><button type="button" onClick={()=>setShowKey(!showKey)}>{showKey?'Hide':'Show'}</button>{value.apiKey&&<button type="button" disabled={disabled} onClick={()=>{setShowKey(false);onChange({...value,apiKey:'',availableModels:undefined});}}>Remove</button>}</div></label>
    <div className="agent-model-picker"><label>Model<select aria-label="AI model" disabled={disabled} value={value.model} onChange={e=>{onChange({...value,model:e.target.value});if(e.target.value)closeMenu(true);}}><option value="">Select a model</option>{modelFamilies[value.provider].map(name=><option key={name} value={familyModel(name)} disabled={models.length>0&&!models.some(model=>model.name===name)}>{name}{models.length>0&&!models.some(model=>model.name===name)?' · Unavailable':''}</option>)}</select></label><button className="text-button" type="button" disabled={disabled||loading||value.apiKey.trim().length<20} onClick={()=>{onChange({...value,availableModels:undefined});setReload(n=>n+1);}}>Refresh availability</button></div>
    {loading&&<p role="status">Loading available text models…</p>}{modelError&&<p role="alert">{modelError}</p>}
    <p>We keep your key in this tab and send it through our server to your provider. Chats use Cloudflare AI Gateway when configured. Model lists come directly from your provider. Your provider bills your project.</p>
   </>}
  </div>
 </details>;
}
