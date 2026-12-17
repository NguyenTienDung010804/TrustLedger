import { useEffect, useState } from 'react'
import Icon3D from '../components/Icon3D'
import { AlertTriangle, Search } from 'lucide-react'
import { Card, PageTitle, Skeleton, useFetch, ErrorBox, EmptyState, Badge, Spinner, useToast, invalidate } from '../components/ui'
import { api, fdate, num, vnd, type Tx } from '../api'
import { useT } from '../i18n'

const PAGE_SIZE = 20 // backend page size (GET /transactions)

export default function Transactions() {
  const [q, setQ] = useState(''); const [dq, setDq] = useState(''); const [page, setPage] = useState(1)
  useEffect(() => { const t = setTimeout(() => { setDq(q.trim()); setPage(1) }, 300); return () => clearTimeout(t) }, [q])
  const f = useFetch<{ items: Tx[]; total: number }>(`/transactions?q=${encodeURIComponent(dq)}&page=${page}`)
  const cats = useFetch<string[]>('/categories')
  const toast = useToast()
  const tr = useT(), tt = tr.tx
  const pages = f.data ? Math.max(1, Math.ceil(f.data.total / PAGE_SIZE)) : 1
  const setCat = async (t: Tx, category: string) => {
    const prev = t.category
    const patch = (c?: string, by?: string) => f.setData(d => d && { ...d, items: d.items.map(x => x.id === t.id ? { ...x, category: c, category_by: by } : x) })
    patch(category, 'user')
    try { await api(`/transactions/${t.id}`, { method: 'PATCH', body: { category } }); invalidate('/dashboard'); toast(tt.updated) }
    catch (e) { patch(prev, t.category_by); toast((e as Error).message, false) }
  }
  return (
    <>
      <PageTitle title={tt.title} sub={f.data ? tt.count(num(f.data.total)) : undefined} />
      <div className="relative mb-3">
        <label htmlFor="tx-search" className="sr-only">{tt.search}</label>
        <Search size={16} className="absolute left-3 top-3.5 text-slate-500" />
        <input id="tx-search" type="search" className="input !pl-9" placeholder={tt.placeholder} value={q} onChange={e => setQ(e.target.value)} />
        {f.loading && f.data && <span className="absolute right-3 top-3 text-slate-500"><Spinner /></span>}
      </div>
      {f.error && <div className="mb-3"><ErrorBox error={f.error} onRetry={f.reload} /></div>}
      {!f.data && !f.error && <div className="space-y-2">{[0, 1, 2, 3, 4].map(i => <Skeleton key={i} className="h-14" />)}</div>}
      {f.data && (
        <Card className={`!p-2 md:!p-4 transition-opacity ${f.loading ? 'opacity-60' : ''}`}>
          {f.data.items.length === 0 && (dq
            ? <EmptyState icon={<Icon3D name="evidence" size={60} />} title={tt.notFound} hint={tt.tryOther} />
            : <EmptyState icon={<Icon3D name="receipt" size={60} />} title={tt.empty} hint={tt.emptyHint} to="/app/upload" cta={tt.cta} />)}
          {f.data.items.map(t => (
            <div key={t.id} className="flex flex-wrap items-center gap-x-3 gap-y-1 py-2.5 px-2 border-b border-slate-100 last:border-0">
              <div className="min-w-0 flex-1 basis-48">
                <p className="text-sm font-medium truncate">{t.description}</p>
                <p className="text-xs text-muted">{fdate(t.date)}{t.counterparty ? ' · ' + t.counterparty : ''}</p>
              </div>
              {t.is_anomaly && <Badge tone="warning"><AlertTriangle size={12} />{tr.common.anomaly}</Badge>}
              {t.source_kind && tt.source[t.source_kind] && <Badge>{tt.source[t.source_kind]}</Badge>}
              <select aria-label={tt.category} className="input !w-auto !py-1 text-xs" value={t.category ?? ''} onChange={e => setCat(t, e.target.value)}>
                {!t.category && <option value="">{tr.common.uncategorized}</option>}
                {(cats.data ?? (t.category ? [t.category] : [])).map(c => <option key={c} value={c}>{tr.common.cats[c] ?? c}</option>)}
              </select>
              <span className={`text-sm font-semibold w-36 text-right tabular-nums ${t.direction === 'in' ? 'text-emerald-700' : 'text-rose-700'}`}>{t.direction === 'in' ? '+' : '−'}{vnd(t.amount)}</span>
            </div>
          ))}
        </Card>
      )}
      {f.data && pages > 1 && (
        <nav aria-label={tt.paging} className="flex justify-center items-center gap-3 mt-4 text-sm">
          <button className="btn btn-ghost" disabled={page <= 1 || f.loading} onClick={() => setPage(p => p - 1)}>{tt.prev}</button>
          <span className="tabular-nums text-slate-600">{tt.page(page, pages)}</span>
          <button className="btn btn-ghost" disabled={page >= pages || f.loading} onClick={() => setPage(p => p + 1)}>{tt.next}</button>
        </nav>
      )}
    </>
  )
}
