import React, {useState} from 'react';
import './studio.css';

export default function BondChat({result}) {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function send(prompt) {
    if (busy || !prompt.trim()) return;
    setQuestion(prompt);
    const next = [...messages, {role:'user', content:prompt.trim()}];
    setBusy(true);
    setError('');
    try {
      const response = await fetch('/api/chat', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({messages:next.slice(-7), valuation: result && {
          clean:result.clean_price, dirty:result.dirty_price, accrued:result.accrued_interest,
          terms:result.terms, sensitivity:result.sensitivity, payments:result.cash_flows.length
        }})
      });
      if (!response.ok) throw new Error('The assistant is unavailable. Please try again shortly.');
      const {reply} = await response.json();
      setMessages([...next, {role:'assistant', content:reply}]);
      setQuestion('');
    } catch { setError('Could not reach the assistant. Your question is ready to retry.'); }
    finally { setBusy(false); }
  }
  return <section className="panel assistant" aria-labelledby="assistant-title">
    <div className="assistant-heading"><span aria-hidden="true">✦</span><div><h2 id="assistant-title">Your AI assistant</h2>
    <p>I’m here to help you understand your bond. Ask in English or Hinglish.</p></div></div>
    <div className="starters">{[result?'Explain my bond price':'What is a coupon?', 'Clean vs. dirty price?', 'Yield ko simple terms mein samjhao'].map(prompt=>
      <button type="button" key={prompt} disabled={busy} onClick={()=>send(prompt)}>{prompt}</button>)}</div>
    <div aria-live="polite">{messages.map((m,i)=><p className={'bubble '+m.role} key={i}><b>{m.role==='user'?'You':'AI assistant'}</b>{m.content}</p>)}</div>
    <form onSubmit={e=>{e.preventDefault();send(question)}}><input aria-label="Question for AI assistant" placeholder="Ask a bond question…" value={question} maxLength={2000} disabled={busy} onChange={e=>setQuestion(e.target.value)}/>
    <button className="primary" disabled={busy || !question.trim()}>{busy?'Thinking…':'Ask →'}</button></form>
    {error && <p role="alert">{error}</p>}</section>;
}
