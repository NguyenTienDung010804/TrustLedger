import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Send, Bot, Info } from 'lucide-react'
import { PageTitle } from '../components/ui'
import { api, ApiError } from '../api'

interface M { role: 'user' | 'assistant'; content: string }
const hints = ['Doanh thu tháng này thế nào?', 'Tôi nên nộp thuế bao nhiêu?', 'Làm sao tăng điểm tín dụng?']

export default function Assistant() {
  const [msgs, setMsgs] = useState<M[]>([{ role: 'assistant', content: 'Xin chào! Tôi có thể giúp gì cho việc kinh doanh của bạn?' }])
  const [text, setText] = useState(''); const [busy, setBusy] = useState(false); const [notice, setNotice] = useState('')
  const end = useRef<HTMLDivElement>(null)
  useEffect(() => { end.current?.scrollIntoView({ behavior: 'smooth' }) }, [msgs, busy])
  const send = async (t: string) => {
    if (!t.trim() || busy) return
    const next = [...msgs, { role: 'user', content: t } as M]
    setMsgs(next); setText(''); setBusy(true); setNotice('')
    try { const r = await api<{ reply: string }>('/ai/chat', { body: { messages: next.slice(1) } }); setMsgs([...next, { role: 'assistant', content: r.reply }]) }
    catch (e) { setNotice(e instanceof ApiError && e.status === 503 ? 'Trợ lý AI chưa được bật (thiếu khóa API). Vui lòng quay lại sau nhé.' : (e as Error).message) } finally { setBusy(false) }
  }
  const submit = (e: FormEvent) => { e.preventDefault(); send(text) }
  return (
    <div className="flex flex-col h-[calc(100vh-9rem)] md:h-[calc(100vh-4rem)]">
      <PageTitle title="Trợ lý AI" />
      <div className="flex-1 overflow-y-auto space-y-3 pr-1">
        {msgs.map((m, i) => (
          <div key={i} className={`flex gap-2 ${m.role === 'user' ? 'justify-end' : ''}`}>
            {m.role === 'assistant' && <span className="h-8 w-8 rounded-full bg-gradient-to-br from-primary to-accent text-white grid place-items-center shrink-0"><Bot size={16} /></span>}
            <div className={`max-w-[80%] rounded-2xl px-4 py-2.5 text-sm whitespace-pre-wrap ${m.role === 'user' ? 'bg-primary text-white' : 'glass'}`}>{m.content}</div>
          </div>
        ))}
        {busy && <div className="skeleton h-10 w-40" />}
        {notice && <div className="rounded-xl bg-amber-50 border border-amber-200 text-amber-800 text-sm p-3 flex gap-2"><Info size={16} className="shrink-0 mt-0.5" />{notice}</div>}
        <div ref={end} />
      </div>
      {msgs.length < 2 && <div className="flex flex-wrap gap-2 my-2">{hints.map(h => <button key={h} onClick={() => send(h)} className="text-xs px-3 py-1.5 rounded-full bg-blue-50 text-primary">{h}</button>)}</div>}
      <form onSubmit={submit} className="flex gap-2 pt-2"><input className="input" placeholder="Nhập câu hỏi..." value={text} onChange={e => setText(e.target.value)} /><button className="btn btn-primary" disabled={busy} aria-label="Gửi"><Send size={16} /></button></form>
    </div>
  )
}
