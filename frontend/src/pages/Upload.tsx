import { useRef, useState, type DragEvent } from 'react'
import { Link } from 'react-router-dom'
import { Camera, FileUp, Trash2, CheckCircle2, Download, ArrowRight } from 'lucide-react'
import { Card, PageTitle, Spinner, useToast, invalidate } from '../components/ui'
import { api } from '../api'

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
  const done = (t: string) => { setMsg({ ok: true, t }); invalidate('/') }
  const fail = (t: string) => { setMsg({ ok: false, t }); toast(t, false) }

  const sendFile = async (file: File) => {
    setBusy(true); setBusyText('Đang đọc file...'); setMsg(null)
    try { const fd = new FormData(); fd.append('file', file); const r = await api<{ added: number; duplicates: number }>('/ingest/file', { form: fd }); done(`Đã thêm ${r.added} giao dịch, bỏ qua ${r.duplicates} trùng.`) }
    catch (e) { fail((e as Error).message) } finally { setBusy(false) }
  }
  const sendPhoto = async (file: File) => {
    setBusy(true); setBusyText('AI đang đọc hóa đơn...'); setMsg(null)
    try { const fd = new FormData(); fd.append('file', file); fd.append('image', file); const r = await api<{ draft: Draft[] }>('/ingest/photo', { form: fd }); setDraft(r.draft) }
    catch (e) { fail((e as { status?: number }).status === 503 ? 'Tính năng đọc ảnh chưa được bật. Vui lòng dùng file CSV/Excel.' : (e as Error).message) } finally { setBusy(false) }
  }
  const confirm = async () => {
    if (!draft) return
    setBusy(true); setBusyText('Đang lưu...')
    try { const r = await api<{ added: number }>('/ingest/photo/confirm', { body: { items: draft } }); done(`Đã lưu ${r.added} giao dịch.`); setDraft(null) }
    catch (e) { fail((e as Error).message) } finally { setBusy(false) }
  }
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) sendFile(f) }
  const upd = (i: number, p: Partial<Draft>) => setDraft(d => d && d.map((r, j) => j === i ? { ...r, ...p } : r))

  return (
    <>
      <PageTitle title="Nhập liệu" sub="Tải file sao kê hoặc chụp ảnh hóa đơn" />
      <div className="grid md:grid-cols-2 gap-4">
        <div role="button" tabIndex={0} aria-label="Chọn file sao kê để tải lên" onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={onDrop} onClick={() => fileRef.current?.click()}
          onKeyDown={e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); fileRef.current?.click() } }}
          className={`cursor-pointer rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${drag ? 'border-primary bg-blue-50' : 'border-slate-300 bg-white hover:border-primary'}`}>
          <FileUp className="mx-auto text-primary mb-2" size={36} />
          <p className="font-semibold">Kéo thả file vào đây</p><p className="text-sm text-muted">CSV, XLSX hoặc XML · cột ngày, số tiền, mô tả</p>
          <input ref={fileRef} type="file" accept=".csv,.xlsx,.xml" hidden onChange={e => { const f = e.target.files?.[0]; if (f) sendFile(f); e.target.value = '' }} />
        </div>
        <button onClick={() => camRef.current?.click()} className="rounded-2xl p-8 text-center bg-gradient-to-br from-primary to-deep text-white shadow-lg">
          <Camera className="mx-auto mb-2" size={36} /><p className="font-semibold">Chụp ảnh hóa đơn</p><p className="text-sm opacity-80">AI sẽ đọc giúp bạn</p>
          <input ref={camRef} type="file" accept="image/*" capture="environment" hidden onChange={e => { const f = e.target.files?.[0]; if (f) sendPhoto(f); e.target.value = '' }} />
        </button>
      </div>
      <p className="mt-3 text-sm text-muted"><a href="/sample-transactions.csv" download className="inline-flex items-center gap-1 text-primary font-medium hover:underline"><Download size={14} />Tải file mẫu</a> để xem định dạng.</p>
      <div aria-live="polite">
        {busy && <div className="mt-4 rounded-xl bg-blue-50 text-primary p-3 text-sm flex gap-2 items-center"><Spinner />{busyText}</div>}
        {msg && !busy && <div className={`mt-4 rounded-xl p-3 text-sm flex flex-wrap gap-2 items-center ${msg.ok ? 'bg-emerald-50 text-emerald-800' : 'bg-rose-50 text-rose-800'}`}>{msg.ok && <CheckCircle2 size={16} />}<span className="flex-1">{msg.t}</span>{msg.ok && <Link to="/app/transactions" className="btn btn-primary !py-1.5">Xem giao dịch<ArrowRight size={14} /></Link>}</div>}
      </div>
      {draft && (
        <Card className="mt-4">
          <h2 className="font-semibold mb-3">Kiểm tra lại trước khi lưu</h2>
          <div className="overflow-x-auto"><table className="w-full text-sm min-w-[560px]">
            <thead><tr className="text-left text-slate-500"><th className="p-1">Ngày</th><th className="p-1">Mô tả</th><th className="p-1">Số tiền</th><th className="p-1">Loại</th><th /></tr></thead>
            <tbody>{draft.map((r, i) => (
              <tr key={i}>
                <td className="p-1"><input aria-label="Ngày" className="input !py-1" type="date" value={r.date} onChange={e => upd(i, { date: e.target.value })} /></td>
                <td className="p-1"><input aria-label="Mô tả" className="input !py-1" value={r.description} onChange={e => upd(i, { description: e.target.value })} /></td>
                <td className="p-1"><input aria-label="Số tiền" className="input !py-1 tabular-nums" type="number" value={r.amount} onChange={e => upd(i, { amount: Number(e.target.value) })} /></td>
                <td className="p-1"><select aria-label="Loại" className="input !py-1" value={r.direction} onChange={e => upd(i, { direction: e.target.value as 'in' | 'out' })}><option value="in">Thu</option><option value="out">Chi</option></select></td>
                <td className="p-1"><button onClick={() => setDraft(d => d && d.filter((_, j) => j !== i))} className="p-2 text-slate-400 hover:text-red-500" aria-label="Xóa"><Trash2 size={16} /></button></td>
              </tr>))}</tbody>
          </table></div>
          {!draft.length && <p className="text-sm text-slate-500 py-2">Không đọc được dòng nào.</p>}
          <div className="flex gap-2 mt-3 justify-end"><button className="btn btn-ghost" onClick={() => setDraft(null)}>Hủy</button><button className="btn btn-primary" disabled={busy || !draft.length} onClick={confirm}>Xác nhận lưu</button></div>
        </Card>
      )}
    </>
  )
}
