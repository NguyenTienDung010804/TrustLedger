import { ShieldCheck } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, EmptyState } from '../components/ui'
import { Gauge } from '../components/Gauge'
import { TxRow } from '../components/TxRow'
import type { Tx } from '../api'

interface T { score: number; tiers: { tier: string; label: string; count: number; pct: number }[]; anomalies: Tx[] }

export default function Trust() {
  const f = useFetch<T>('/trust')
  return (
    <>
      <PageTitle title="Độ tin cậy dữ liệu" sub="Giao dịch có chứng từ càng nhiều, điểm càng cao" />
      <Page f={f} skel={<Skeleton className="h-72" />}>{d => {
        const total = d.tiers.reduce((s, t) => s + t.count, 0)
        if (!total) return <Card><EmptyState icon={<ShieldCheck size={22} />} title="Chưa có dữ liệu" hint="Nhập sao kê hoặc hóa đơn để tính độ tin cậy." to="/app/upload" cta="Nhập dữ liệu" /></Card>
        return (
          <div className="grid md:grid-cols-2 gap-4">
            <Card className="text-center"><Gauge score={d.score} label="Độ tin cậy" /><div className="mt-4 space-y-3 text-left">
              {d.tiers.map(t => (
                <div key={t.tier}><div className="flex justify-between text-sm"><span>{t.label}</span><span className="text-muted tabular-nums">{t.count} ({t.pct.toFixed(0)}%)</span></div>
                  <div className="h-2.5 rounded-full bg-slate-100 mt-1 overflow-hidden"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: t.pct + '%' }} /></div></div>
              ))}</div></Card>
            <Card><h2 className="text-base font-semibold mb-2">Giao dịch bất thường</h2>{d.anomalies.length ? d.anomalies.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-muted">Không có giao dịch bất thường.</p>}</Card>
          </div>
        )
      }}</Page>
    </>
  )
}
