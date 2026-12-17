import { ArrowRight } from 'lucide-react'
import Icon3D from '../components/Icon3D'
import { Link } from 'react-router-dom'
import { Card, PageTitle, Page, useFetch, Skeleton, EmptyState } from '../components/ui'
import { Gauge } from '../components/Gauge'
import { TxRow } from '../components/TxRow'
import { pct, type Tx } from '../api'
import { useT } from '../i18n'

interface T { score: number; tiers: { tier: string; label: string; count: number; pct: number }[]; anomalies: Tx[] }

export default function Trust() {
  const f = useFetch<T>('/trust')
  const tt = useT().trust
  return (
    <>
      <PageTitle title={tt.title} sub={tt.sub} />
      <Page f={f} skel={<Skeleton className="h-72" />}>{d => {
        const total = d.tiers.reduce((s, t) => s + t.count, 0)
        if (!total) return <Card><EmptyState icon={<Icon3D name="shield" size={60} />} title={tt.empty} hint={tt.emptyHint} to="/app/upload" cta={tt.cta} /></Card>
        return (
          <div className="grid md:grid-cols-2 gap-4">
            <Card className="text-center"><Gauge score={d.score} label={tt.gauge} /><div className="mt-4 space-y-3 text-left">
              {d.tiers.map(t => (
                <div key={t.tier}><div className="flex justify-between text-sm"><span>{t.label}</span><span className="text-muted tabular-nums">{t.count} ({pct(t.pct, 0)})</span></div>
                  <div className="h-2.5 rounded-full bg-slate-100 mt-1 overflow-hidden"><div className="h-full rounded-full bg-primary" style={{ width: t.pct + '%' }} /></div></div>
              ))}</div>
              <Link to="/app/passport" className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline">{tt.seePassport}<ArrowRight size={14} /></Link></Card>
            <Card><h2 className="text-base font-semibold mb-2">{tt.anomalies}</h2>{d.anomalies.length ? d.anomalies.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-muted">{tt.noAnomalies}</p>}</Card>
          </div>
        )
      }}</Page>
    </>
  )
}
