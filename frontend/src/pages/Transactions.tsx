import { useEffect, useState } from 'react'
import { AlertTriangle, Search, Receipt } from 'lucide-react'
import { Card, PageTitle, Skeleton, useFetch, ErrorBox, EmptyState, Badge, Spinner, useToast, invalidate } from '../components/ui'
import { api, fdate, vnd, type Tx } from '../api'

const PAGE_SIZE = 20 // backend page size (GET /transactions)

export default function Transactions() {
  const [q, setQ] = useState(''); const [dq, setDq] = useState(''); const [page, setPage] = useState(1)
  useEffect(() => { const t = setTimeout(() => { setDq(q.trim()); setPage(1) }, 300); return () => clearTimeout(t) }, [q])
  const f = useFetch<{ items: Tx[]; total: number }>(`/transactions?q=${encodeURIComponent(dq)}&page=${page}`)
  const cats = useFetch<string[]>('/categories')
  const toast = useToast()
  const pages = f.data ? Math.max(1, Math.ceil(f.data.total / PAGE_SIZE)) : 1
  const setCat = async (t: Tx, category: string) => {
    const prev = t.category
    const patch = (c?: string, by?: string) => f.setData(d => d && { ...d, items: d.items.map(x => x.id === t.id ? { ...x, category: c, category_by: by } : x) })
    patch(category, 'user')
    try { await api(`/transactions/${t.id}`, { method: 'PATCH', body: { category } }); invalidate('/dashboard'); toast('Đã cập nhật danh mục') }
    catch (e) { patch(prev, t.category_by); toast((e as Error).message, false) }
  }
  return (
    <>
      <PageTitle title="Giao dịch" sub={f.data ? `${f.data.total.toLocaleString('vi-VN')} giao dịch` : undefined} />
      <div className="relative mb-3">
        <label htmlFor="tx-search" className="sr-only">Tìm giao dịch</label>
        <Search size={16} className="absolute left-3 top-3.5 text-slate-500" />
        <input id="tx-search" type="search" className="input !pl-9" placeholder="Tìm theo mô tả, đối tác..." value={q} onChange={e => setQ(e.target.value)} />
        {f.loading && f.data && <span className="absolute right-3 top-3 text-slate-500"><Spinner /></span>}
      </div>
      {f.error && <div className="mb-3"><ErrorBox error={f.error} onRetry={f.reload} /></div>}
      {!f.data && !f.error && <div className="space-y-2">{[0, 1, 2, 3, 4].map(i => <Skeleton key={i} className="h-14" />)}</div>}
      {f.data && (
        <Card className={`!p-2 md:!p-4 transition-opacity ${f.loading ? 'opacity-60' : ''}`}>
          {f.data.items.length === 0 && (dq
            ? <EmptyState icon={<Search size={22} />} title="Không tìm thấy giao dịch" hint="Thử từ khóa khác." />
            : <EmptyState icon={<Receipt size={22} />} title="Chưa có giao dịch" hint="Nhập sao kê hoặc chụp hóa đơn để bắt đầu." to="/app/upload" cta="Nhập dữ liệu" />)}
          {f.data.items.map(t => (
            <div key={t.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 px-2 border-b border-slate-100 last:border-0">
              <div className="min-w-0 flex-1 basis-48">
                <p className="text-sm font-medium truncate">{t.description}</p>
                <p className="text-xs text-muted">{fdate(t.date)}{t.counterparty ? ' · ' + t.counterparty : ''}</p>
              </div>
              {t.is_anomaly && <Badge tone="warning"><AlertTriangle size={12} />Bất thường</Badge>}
              <select aria-label="Danh mục" className="input !w-auto !py-1 text-xs" value={t.category ?? ''} onChange={e => setCat(t, e.target.value)}>
                {!t.category && <option value="">Chưa phân loại</option>}
                {(cats.data ?? (t.category ? [t.category] : [])).map(c => <option key={c}>{c}</option>)}
              </select>
              <span className={`text-sm font-semibold w-36 text-right tabular-nums ${t.direction === 'in' ? 'text-emerald-700' : 'text-rose-700'}`}>{t.direction === 'in' ? '+' : '−'}{vnd(t.amount)}</span>
            </div>
          ))}
        </Card>
      )}
      {f.data && pages > 1 && (
        <nav aria-label="Phân trang" className="flex justify-center items-center gap-3 mt-4 text-sm">
          <button className="btn btn-ghost" disabled={page <= 1 || f.loading} onClick={() => setPage(p => p - 1)}>Trước</button>
          <span className="tabular-nums text-slate-600">Trang {page}/{pages}</span>
          <button className="btn btn-ghost" disabled={page >= pages || f.loading} onClick={() => setPage(p => p + 1)}>Sau</button>
        </nav>
      )}
    </>
  )
}
