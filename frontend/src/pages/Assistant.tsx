import { Fragment, useEffect, useRef, useState, type FormEvent, type ReactNode } from 'react'
import { Send, Bot, Info, RotateCcw } from 'lucide-react'
import { PageTitle } from '../components/ui'
import { api, ApiError } from '../api'
import { useT } from '../i18n'
import { getLang } from '../i18n/store'

interface M { role: 'user' | 'assistant'; content: string }

/** Minimal safe markdown: **bold**, bullet/numbered lists, line breaks. */
function inline(s: string): ReactNode[] {
  return s.split(/(\*\*[^*]+\*\*)/g).map((p, i) => p.startsWith('**') && p.endsWith('**') ? <strong key={i}>{p.slice(2, -2)}</strong> : <Fragment key={i}>{p}</Fragment>)
}
function Md({ text }: { text: string }) {
  const out: ReactNode[] = []; let list: { ordered: boolean; items: string[] } | null = null
  const flush = () => { if (list) { const L = list.ordered ? 'ol' : 'ul'; out.push(<L key={out.length} className={`${list.ordered ? 'list-decimal' : 'list-disc'} pl-5 space-y-0.5`}>{list.items.map((t, i) => <li key={i}>{inline(t)}</li>)}</L>); list = null } }
  for (const raw of text.split('\n')) {
    const line = raw.trimEnd()
    const b = /^\s*[-*•]\s+(.*)$/.exec(line), n = /^\s*\d+[.)]\s+(.*)$/.exec(line)
    if (b || n) { const ordered = !!n; if (!list || list.ordered !== ordered) { flush(); list = { ordered, items: [] } } list.items.push((b ?? n)![1]); continue }
    flush()
    if (!line.trim()) continue
    const h = /^#{1,4}\s+(.*)$/.exec(line)
    out.push(<p key={out.length} className={h ? 'font-semibold' : ''}>{inline(h ? h[1] : line)}</p>)
  }
  flush()
  return <div className="space-y-1.5">{out}</div>
}

export default function Assistant() {
  const ta2 = useT().ai
  const GREETING: M = { role: 'assistant', content: ta2.greeting }
  const [msgs, setMsgs] = useState<M[]>([GREETING])
  const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const [notice, setNotice] = useState('')
  const end = useRef<HTMLDivElement>(null); const ta = useRef<HTMLTextAreaElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth', block: 'end' }) }, [msgs, busy])
  useEffect(() => { const el = ta.current; if (el) { el.style.height = 'auto'; el.style.height = Math.min(el.scrollHeight, 140) + 'px' } }, [text])
  const send = async (t: string) => {
    if (!t.trim() || busy) return
    const next = [...msgs, { role: 'user', content: t.trim() } as M]
    setMsgs(next); setText(''); setBusy(true); setNotice('')
    try { const r = await api<{ reply: string }>('/ai/chat', { body: { messages: next.slice(1), lang: getLang() } }); setMsgs([...next, { role: 'assistant', content: r.reply }]) }
    catch (e) { setNotice(e instanceof ApiError && e.status === 503 ? ta2.off : (e as Error).message) } finally { setBusy(false) }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); send(text) }
  const reset = () => { setMsgs([GREETING]); setNotice(''); setText('') }
  return (
    <div className="flex flex-col h-[calc(100dvh-11rem)] md:h-[calc(100dvh-4rem)]">
      <PageTitle title={ta2.title} sub={ta2.sub} right={msgs.length > 1 ? <button className="btn btn-ghost !py-1.5" onClick={reset}><RotateCcw size={14} />{ta2.newChat}</button> : undefined} />
      <div className="flex-1 overflow-y-auto space-y-3 pr-1" aria-live="polite" aria-busy={busy}>
        {msgs.map((m, i) => (
          <div key={i} className={`flex gap-2 ${m.role === 'user' ? 'justify-end' : ''}`}>
            {m.role === 'assistant' && <span className="h-8 w-8 rounded-full bg-primary text-white grid place-items-center shrink-0"><Bot size={16} /></span>}
            <div className={`max-w-[85%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed ${m.role === 'user' ? 'bg-primary text-white rounded-br-md whitespace-pre-wrap' : 'card rounded-bl-md'}`}>{m.role === 'assistant' ? <Md text={m.content} /> : m.content}</div>
          </div>
        ))}
        {busy && <div className="flex gap-2"><span className="h-8 w-8 rounded-full bg-primary text-white grid place-items-center shrink-0"><Bot size={16} /></span><div className="card rounded-2xl px-4 py-3 typing flex gap-1" aria-label={ta2.typing}>{[0, 1, 2].map(i => <span key={i} className="h-2 w-2 rounded-full bg-slate-400" />)}</div></div>}
        {notice && <div role="alert" className="rounded-xl bg-amber-50 border border-amber-200 text-amber-900 text-sm p-3 flex gap-2"><Info size={16} className="shrink-0 mt-0.5" />{notice}</div>}
        <div ref={end} />
      </div>
      <div className="flex gap-2 overflow-x-auto no-scrollbar py-2 -mx-1 px-1">{ta2.hints.map(h => <button key={h} disabled={busy} onClick={() => send(h)} className="shrink-0 text-xs px-3 py-1.5 rounded-full bg-blue-50 text-primary font-medium hover:bg-blue-100 disabled:opacity-50">{h}</button>)}</div>
      <form onSubmit={submit} className="flex gap-2 items-end sticky bottom-[calc(4.5rem+env(safe-area-inset-bottom))] md:bottom-4 bg-bg py-2 z-10">
        <label htmlFor="ai-input" className="sr-only">{ta2.question}</label>
        <textarea id="ai-input" ref={ta} rows={1} enterKeyHint="send" className="input resize-none" placeholder={ta2.placeholder} value={text} onChange={e => setText(e.target.value)}
          onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); send(text) } }} />
        <button className="btn btn-primary h-11 w-11 !p-0 shrink-0" disabled={busy || !text.trim()} aria-label={ta2.send}><Send size={16} /></button>
      </form>
    </div>
  )
}
