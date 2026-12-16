import { useEffect } from 'react'
import { ArrowDownLeft, ArrowUpRight, Wallet, TrendingUp, Upload } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Stat, EmptyState } from '../components/ui'
import { TxRow } from '../components/TxRow'
import MonthlyChart from '../components/MonthlyChart'
import { short, vnd, type Tx } from '../api'
import { warmRoutes } from '../routes'

interface D { income: number; expense: number; net: number; revenue_12m: number; threshold_pct: number; monthly: { month: string; income: number; expense: number }[]; recent: Tx[] }

const Money = ({ v }: { v: number }) => <><span className="md:hidden">{short(v)}</span><span className="hidden md:inline">{vnd(v)}</span></>

export default function Dashboard() {
  const f = useFetch<D>('/dashboard')
  useEffect(() => {
    const w = window as Window & { requestIdleCallback?: (cb: () => void) => number }
    const run = () => warmRoutes()
    if (w.requestIdleCallback) w.requestIdleCallback(run); else setTimeout(run, 1500)
  }, [])
  return (
    <>
      <PageTitle title="Tổng quan" sub="Tình hình kinh doanh tháng này" />
      <Page f={f} skel={<div className="space-y-3"><div className="grid grid-cols-2 lg:grid-cols-4 gap-3">{[0, 1, 2, 3].map(i => <Skeleton key={i} className="h-28" />)}</div><Skeleton className="h-72" /></div>}>
        {d => {
          const empty = !d.recent.length && !d.revenue_12m && !d.income && !d.expense
          if (empty) return <Card><EmptyState icon={<Upload size={22} />} title="Chưa có dữ liệu" hint="Tải file sao kê hoặc chụp ảnh hóa đơn để bắt đầu ghi sổ tự động." to="/app/upload" cta="Nhập dữ liệu ngay" /></Card>
          const pct = Math.min(100, d.threshold_pct)
          const m = d.monthly, prev = m[m.length - 2]
          return (
            <div className="space-y-4">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <Stat label="Thu" value={<Money v={d.income} />} icon={<ArrowDownLeft size={16} />} tone="success" sub={prev && <>Tháng trước {short(prev.income)}</>} />
                <Stat label="Chi" value={<Money v={d.expense} />} icon={<ArrowUpRight size={16} />} tone="danger" sub={prev && <>Tháng trước {short(prev.expense)}</>} />
                <Stat label="Lãi ròng" value={<Money v={d.net} />} icon={<Wallet size={16} />} tone={d.net >= 0 ? 'primary' : 'danger'} />
                <Stat label="Doanh thu 12 tháng" value={<Money v={d.revenue_12m} />} icon={<TrendingUp size={16} />} tone="primary" />
              </div>
              <Card>
                <div className="flex justify-between text-sm mb-2"><span className="font-semibold">Ngưỡng doanh thu 1 tỷ đồng/năm</span><span className="text-muted tabular-nums">{d.threshold_pct.toLocaleString('vi-VN', { maximumFractionDigits: 1 })}%</span></div>
                <div className="h-2.5 rounded-full bg-slate-100 overflow-hidden" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}><div className={`h-full rounded-full ${pct > 85 ? 'bg-gradient-to-r from-amber-500 to-red-600' : 'bg-gradient-to-r from-primary to-accent'}`} style={{ width: pct + '%' }} /></div>
                <p className="text-xs text-muted mt-2 tabular-nums">{vnd(d.revenue_12m)} / 1.000.000.000 ₫</p>
              </Card>
              {m.length > 0 && <Card><MonthlyChart data={m} /></Card>}
              <Card><h2 className="text-base font-semibold mb-2">Giao dịch gần đây</h2>{d.recent.length ? d.recent.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-muted">Chưa có giao dịch.</p>}</Card>
            </div>
          )
        }}
      </Page>
    </>
  )
}
