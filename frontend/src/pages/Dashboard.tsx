import { useEffect } from 'react'
import { ArrowDownLeft, ArrowUpRight, Wallet, TrendingUp, Upload } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Stat, EmptyState } from '../components/ui'
import { TxRow } from '../components/TxRow'
import MonthlyChart from '../components/MonthlyChart'
import { pct as fpct, short, vnd, type Tx } from '../api'
import { warmRoutes } from '../routes'
import { useT } from '../i18n'
import { CreditHero, Suggestions, useCreditSummary } from '../components/Credit'

interface D { income: number; expense: number; net: number; revenue_12m: number; threshold_pct: number; monthly: { month: string; income: number; expense: number }[]; recent: Tx[] }

const Money = ({ v }: { v: number }) => <><span className="md:hidden">{short(v)}</span><span className="hidden md:inline">{vnd(v)}</span></>

export default function Dashboard() {
  const f = useFetch<D>('/dashboard')
  const t = useT(), td = t.dash
  const cs = useCreditSummary()
  useEffect(() => {
    const w = window as Window & { requestIdleCallback?: (cb: () => void) => number }
    const run = () => warmRoutes()
    if (w.requestIdleCallback) w.requestIdleCallback(run); else setTimeout(run, 1500)
  }, [])
  return (
    <>
      <PageTitle title={td.title} sub={td.sub} />
      {cs.data ? <div className="space-y-4 mb-4"><CreditHero p={cs.data} /><Suggestions items={cs.data.suggestions} compact /></div>
        : cs.loading ? <Skeleton className="h-64 !rounded-3xl mb-4" /> : null}
      <Page f={f} skel={<div className="space-y-3"><div className="grid grid-cols-2 lg:grid-cols-4 gap-3">{[0, 1, 2, 3].map(i => <Skeleton key={i} className="h-28" />)}</div><Skeleton className="h-72" /></div>}>
        {d => {
          const empty = !d.recent.length && !d.revenue_12m && !d.income && !d.expense
          if (empty) return <Card><EmptyState icon={<Upload size={22} />} title={td.emptyTitle} hint={td.emptyHint} to="/app/upload" cta={td.emptyCta} /></Card>
          const pct = Math.min(100, d.threshold_pct)
          const m = d.monthly, prev = m[m.length - 2]
          return (
            <div className="space-y-4">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <Stat label={t.common.income} value={<Money v={d.income} />} icon={<ArrowDownLeft size={16} />} tone="success" sub={prev && <>{td.lastMonth} {short(prev.income)}</>} />
                <Stat label={t.common.expense} value={<Money v={d.expense} />} icon={<ArrowUpRight size={16} />} tone="danger" sub={prev && <>{td.lastMonth} {short(prev.expense)}</>} />
                <Stat label={td.net} value={<Money v={d.net} />} icon={<Wallet size={16} />} tone={d.net >= 0 ? 'primary' : 'danger'} />
                <Stat label={td.rev12} value={<Money v={d.revenue_12m} />} icon={<TrendingUp size={16} />} tone="primary" />
              </div>
              <Card>
                <div className="flex justify-between text-sm mb-2"><span className="font-semibold">{td.threshold}</span><span className="text-muted tabular-nums">{fpct(d.threshold_pct)}</span></div>
                <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}><div className={`h-full rounded-full ${pct > 85 ? 'bg-gradient-to-r from-amber-500 to-red-600' : 'bg-gradient-to-r from-primary to-accent'}`} style={{ width: pct + '%' }} /></div>
                <p className="text-xs text-muted mt-2 tabular-nums">{vnd(d.revenue_12m)} / {vnd(1e9)}</p>
              </Card>
              {m.length > 0 && <Card><MonthlyChart data={m} /></Card>}
              <Card><h2 className="text-base font-semibold mb-2">{td.recent}</h2>{d.recent.length ? d.recent.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-muted">{td.noTx}</p>}</Card>
            </div>
          )
        }}
      </Page>
    </>
  )
}
