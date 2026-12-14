import { useEffect, useState } from 'react'
import { AlertTriangle, Search } from 'lucide-react'
import { Card, PageTitle, Skeleton, useFetch, ErrorBox } from '../components/ui'
import { api, fdate, vnd, type Tx } from '../api'

export default function Transactions() {
  const [q, setQ] = useState(''); const [dq, setDq] = useState(''); const [page, setPage] = useState(1)
  useEffect(() => { const t = setTimeout(() => { setDq(q); setPage(1) }, 300); return () => clearTimeout(t) }, [q])
  const f = useFetch<{ items: Tx[]; total: number }>(`/transactions?q=${encodeURIComponent(dq)}&page=${page}`)
  const cats = useFetch<string[]>('/categories')
  const [err, setErr] = useState('')
  const setCat = async (t: Tx, category: string) => {
    setErr('')
    try { await api(`/transactions/${t.id}`, { method: 'PATCH', body: { category } }); f.setData(d => d && { ...d, items: d.items.map(x => x.id === t.id ? { ...x, category, category_by: 'user' } : x) }) }
    catch (e) { setErr((e as Error).message) }
  }
  return (
    <>
      <PageTitle title="Giao dịch" />
      <div className="relative mb-3"><Search size={16} className="absolute left-3 top-3.5 text-slate-400" /><input className="input !pl-9" placeholder="Tìm theo mô tả, đối tác..." value={q} onChange={e => setQ(e.target.value)} /></div>
      {err && <p className="text-sm text-red-600 mb-2">{err}</p>}
      {f.error && <ErrorBox error={f.error} onRetry={f.reload} />}
      {!f.data && !f.error && <div className="space-y-2">{[0, 1, 2, 3, 4].map(i => <Skeleton key={i} className="h-14" />)}</div>}
      {f.data && (
        <Card className="!p-2 md:!p-4">
          {f.data.items.length === 0 && <p className="p-4 text-sm text-slate-500">Không có giao dịch.</p>}
          {f.data.items.map(t => (
            <div key={t.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 px-2 border-b border-slate-100 last:border-0">
              <div className="min-w-0 flex-1 basis-48">
                <p className="text-sm font-medium truncate">{t.description}</p>
                <p className="text-xs text-slate-500">{fdate(t.date)}{t.counterparty ? ' · ' + t.counterparty : ''}</p>
              </div>
              {t.is_anomaly && <span className="inline-flex items-center gap-1 text-xs bg-amber-100 text-amber-700 px-2 py-0.5 rounded-full"><AlertTriangle size={12} />Bất thường</span>}
              <select className="input !w-auto !py-1 text-xs" value={t.category ?? ''} onChange={e => setCat(t, e.target.value)}>
                {!t.category && <option value="">Chưa phân loại</option>}
                {(cats.data ?? (t.category ? [t.category] : [])).map(c => <option key={c}>{c}</option>)}
              </select>
              <span className={`text-sm font-semibold w-32 text-right ${t.direction === 'in' ? 'text-emerald-600' : 'text-rose-600'}`}>{t.direction === 'in' ? '+' : '-'}{vnd(t.amount)}</span>
            </div>
          ))}
        </Card>
      )}
      {f.data && f.data.total > f.data.items.length && (
        <div className="flex justify-center items-center gap-3 mt-3 text-sm">
          <button className="btn btn-ghost" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Trước</button><span>Trang {page}</span>
          <button className="btn btn-ghost" disabled={page * Math.max(f.data.items.length, 1) >= f.data.total} onClick={() => setPage(p => p + 1)}>Sau</button>
        </div>
      )}
    </>
  )
}
