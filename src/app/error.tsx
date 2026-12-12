'use client';
export default function ErrorPage({reset}:{reset:()=>void}){
 return <main className="empty-state"><h1>Directory temporarily unavailable</h1><p>We could not load the faculty directory. Please try again.</p><button className="primary-button" onClick={reset}>Try again</button></main>;
}
