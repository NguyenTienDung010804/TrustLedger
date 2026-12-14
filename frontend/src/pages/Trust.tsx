import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { Gauge } from './Health'
import { TxRow } from './Dashboard'
import type { Tx } from '../api'

interface T { score: number; tiers: { tier: string; label: string; count: number; pct: number }[]; anomalies: Tx[] }

export default function Trust() {
  const f = useFetch<T>('/trust')
  return (
    <>
      <PageTitle title="Độ tin cậy dữ liệu" sub="Giao dịch có chứng từ càng nhiều, điểm càng cao" />
      <Page f={f} skel={<Skeleton className="h-72" />}>{d => (
        <div className="grid md:grid-cols-2 gap-4">
          <Card className="text-center"><Gauge score={d.score} /><div className="mt-4 space-y-3 text-left">
            {d.tiers.map(t => (
              <div key={t.tier}><div className="flex justify-between text-sm"><span>{t.label}</span><span className="text-slate-500">{t.count} ({t.pct.toFixed(0)}%)</span></div>
                <div className="h-2.5 rounded-full bg-slate-200 mt-1 overflow-hidden"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: t.pct + '%' }} /></div></div>
            ))}</div></Card>
          <Card><h2 className="font-semibold mb-2">Giao dịch bất thường</h2>{d.anomalies.length ? d.anomalies.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-slate-500">Không có giao dịch bất thường.</p>}</Card>
        </div>
      )}</Page>
    </>
  )
}
