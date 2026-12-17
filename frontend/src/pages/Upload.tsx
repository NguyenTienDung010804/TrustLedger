import { useRef, useState, type DragEvent } from 'react'
import Icon3D from '../components/Icon3D'
import { Link } from 'react-router-dom'
import { Trash2, CheckCircle2, Download, ArrowRight } from 'lucide-react'
import { Card, PageTitle, Spinner, useToast, invalidate } from '../components/ui'
import { api } from '../api'
import { useT } from '../i18n'

interface Draft { date: string; amount: number; direction: 'in' | 'out'; description: string }

export default function Upload() {
  const fileRef = useRef<HTMLInputElement>(null)
  const camRef = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null)
  const [draft, setDraft] = useState<Draft[] | null>(null)
  const [busyText, setBusyText] = useState('')
  const toast = useToast()
  const t = useT(), tu = t.upload
  const done = (t: string) => { setMsg({ ok: true, t }); invalidate('/') }
  const fail = (t: string) => { setMsg({ ok: false, t }); toast(t, false) }

  const sendFile = async (file: File) => {
    setBusy(true); setBusyText(tu.reading); setMsg(null)
    try { const fd = new FormData(); fd.append('file', file); const r = await api<{ added: number; duplicates: number }>('/ingest/file', { form: fd }); done(tu.added(r.added, r.duplicates)) }
    catch (e) { fail((e as Error).message) } finally { setBusy(false) }
  }
  const sendPhoto = async (file: File) => {
    setBusy(true); setBusyText(tu.aiReading); setMsg(null)
    try { const fd = new FormData(); fd.append('file', file); fd.append('image', file); const r = await api<{ draft: Draft[] }>('/ingest/photo', { form: fd }); setDraft(r.draft) }
    catch (e) { fail((e as { status?: number }).status === 503 ? tu.photoOff : (e as Error).message) } finally { setBusy(false) }
  }
  const confirm = async () => {
    if (!draft) return
    setBusy(true); setBusyText(tu.saving)
    try { const r = await api<{ added: number }>('/ingest/photo/confirm', { body: { items: draft } }); done(tu.saved(r.added)); setDraft(null) }
    catch (e) { fail((e as Error).message) } finally { setBusy(false) }
  }
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) sendFile(f) }
  const upd = (i: number, p: Partial<Draft>) => setDraft(d => d && d.map((r, j) => j === i ? { ...r, ...p } : r))

  return (
    <>
      <PageTitle title={tu.title} sub={tu.sub} />
      <div className="grid md:grid-cols-2 gap-4">
        <div role="button" tabIndex={0} aria-label={tu.pick} onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={onDrop} onClick={() => fileRef.current?.click()}
          onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileRef.current?.click() } }}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${drag ? 'border-primary bg-blue-50' : 'border-slate-300 bg-white hover:border-primary'}`}>
          <Icon3D name="upload" size={56} className="mx-auto mb-2" />
          <p className="font-semibold">{tu.drop}</p><p className="text-sm text-muted">{tu.formats}</p>
          <input ref={fileRef} type="file" accept=".csv,.xlsx,.xml" hidden onChange={e => { const f = e.target.files?.[0]; if (f) sendFile(f); e.target.value = '' }} />
        </div>
        <button onClick={() => camRef.current?.click()} className="rounded-2xl p-8 text-center bg-primary text-white shadow-lg transition ">
          <Icon3D name="receipt" size={56} className="mx-auto mb-2" /><p className="font-semibold">{tu.photo}</p><p className="text-sm opacity-80">{tu.photoSub}</p>
          <input ref={camRef} type="file" accept="image/*" capture="environment" hidden onChange={e => { const f = e.target.files?.[0]; if (f) sendPhoto(f); e.target.value = '' }} />
        </button>
      </div>
      <p className="mt-3 text-sm text-muted"><a href="/sample-transactions.csv" download className="inline-flex items-center gap-1 text-primary font-medium hover:underline"><Download size={14} />{tu.sample}</a>{tu.sampleTail}</p>
      <div className="mt-3 rounded-xl bg-amber-50 border border-amber-200 p-3 text-sm text-amber-900"><p className="font-semibold">{tu.tipTitle}</p><p className="mt-0.5">{tu.tip}</p></div>
      <div aria-live="polite">
        {busy && <div className="mt-4 rounded-xl bg-primary-soft text-primary p-3 text-sm flex gap-2 items-center"><Spinner />{busyText}</div>}
        {msg && !busy && <div className={`mt-4 rounded-xl p-3 text-sm flex flex-wrap gap-2 items-center ${msg.ok ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>{msg.ok && <CheckCircle2 size={16} />}<span className="flex-1">{msg.t}</span>{msg.ok && <Link to="/app/transactions" className="btn btn-primary !py-1.5">{tu.view}<ArrowRight size={14} /></Link>}</div>}
      </div>
      {draft && (
        <Card className="mt-4">
          <h2 className="font-semibold mb-3">{tu.review}</h2>
          <div className="hidden md:grid grid-cols-[160px_1fr_150px_130px_44px] gap-2 px-1 pb-1 text-xs text-ink-2"><span>{tu.date}</span><span>{tu.desc}</span><span>{tu.amount}</span><span>{tu.type}</span><span /></div>
          <ul className="divide-y divide-line md:divide-y-0">{draft.map((r, i) => (
            <li key={i} className="grid grid-cols-2 md:grid-cols-[160px_1fr_150px_130px_44px] gap-2 py-3 md:py-1 items-center">
              <input aria-label={tu.date} className="input" type="date" value={r.date} onChange={e => upd(i, { date: e.target.value })} />
              <input aria-label={tu.amount} className="input tabular-nums md:order-3" type="number" inputMode="numeric" value={r.amount} onChange={e => upd(i, { amount: Number(e.target.value) })} />
              <input aria-label={tu.desc} className="input col-span-2 md:col-span-1 md:order-2" value={r.description} onChange={e => upd(i, { description: e.target.value })} />
              <select aria-label={tu.type} className="input md:order-4" value={r.direction} onChange={e => upd(i, { direction: e.target.value as 'in' | 'out' })}><option value="in">{t.common.income}</option><option value="out">{t.common.expense}</option></select>
              <button onClick={() => setDraft(d => d && d.filter((_, j) => j !== i))} className="md:order-5 justify-self-end grid place-items-center h-11 w-11 rounded-lg text-ink-3 hover:text-danger hover:bg-surface-2" aria-label={t.common.remove}><Trash2 size={18} /></button>
            </li>))}</ul>
          {!draft.length && <p className="text-sm text-slate-500 py-2">{tu.none}</p>}
          <div className="flex gap-2 mt-3 justify-end sticky bottom-[calc(4.5rem+env(safe-area-inset-bottom))] md:static bg-surface py-2 -mx-1 px-1"><button className="btn btn-ghost flex-1 md:flex-none" onClick={() => setDraft(null)}>{t.common.cancel}</button><button className="btn btn-primary flex-1 md:flex-none" disabled={busy || !draft.length} onClick={confirm}>{tu.confirm}</button></div>
        </Card>
      )}
    </>
  )
}
