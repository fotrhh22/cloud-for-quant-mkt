import Markdown from 'react-markdown';

export default function ChatMarkdown({text}:{text:string}){
 return <div className="chat-markdown"><Markdown skipHtml unwrapDisallowed allowedElements={['p','strong','em','ol','ul','li','br','code','pre','blockquote','hr','h1','h2','h3','h4','h5','h6']}>{text}</Markdown></div>;
}
