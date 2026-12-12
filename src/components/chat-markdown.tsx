import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

export default function ChatMarkdown({text}:{text:string}){
 return <div className="chat-markdown"><Markdown remarkPlugins={[remarkGfm]} skipHtml unwrapDisallowed allowedElements={['p','strong','em','del','ol','ul','li','br','code','pre','blockquote','hr','h1','h2','h3','h4','h5','h6','table','thead','tbody','tr','th','td']} components={{table:({children})=><div className="chat-table-scroll" role="region" aria-label="Answer table" tabIndex={0}><table>{children}</table></div>}}>{text}</Markdown></div>;
}
