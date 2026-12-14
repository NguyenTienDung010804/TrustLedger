import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowDownLeft, ArrowUpRight, Wallet, AlertTriangle } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { short, vnd, fdate, type Tx } from '../api'

interface D { income: number; expense: number; net: number; revenue_12m: number; threshold_pct: number; monthly: { month: string; income: number; expense: number }[]; recent: Tx[] }

export function TxRow({ t }: { t: Tx }) {
  return (
    <div className="flex items-center gap-3 py-2.5 border-b border-slate-100 last:border-0">
      <span className={`h-9 w-9 rounded-xl grid place-items-center shrink-0 ${t.direction === 'in' ? 'bg-emerald-100 text-emerald-600' : 'bg-rose-100 text-rose-600'}`}>{t.direction === 'in' ? <ArrowDownLeft size={18} /> : <ArrowUpRight size={18} />}</span>
      <div className="min-w-0 flex-1"><p className="text-sm font-medium truncate">{t.description}</p><p className="text-xs text-slate-500">{fdate(t.date)} · {t.category ?? 'Chưa phân loại'}</p></div>
      {t.is_anomaly && <AlertTriangle size={16} className="text-amber-500" />}
      <span className={`text-sm font-semibold ${t.direction === 'in' ? 'text-emerald-600' : 'text-rose-600'}`}>{t.direction === 'in' ? '+' : '-'}{vnd(t.amount)}</span>
    </div>
  )
}

export default function Dashboard() {
  const f = useFetch<D>('/dashboard')
  return (
    <>
      <PageTitle title="Tổng quan" sub="Tình hình kinh doanh tháng này" />
      <Page f={f} skel={<div className="space-y-3"><div className="grid grid-cols-2 lg:grid-cols-4 gap-3">{[0, 1, 2, 3].map(i => <Skeleton key={i} className="h-24" />)}</div><Skeleton className="h-72" /></div>}>
        {d => {
          const pct = Math.min(100, d.threshold_pct)
          const kp = [
            { l: 'Thu', v: d.income, c: 'from-emerald-500 to-teal-500', i: ArrowDownLeft },
            { l: 'Chi', v: d.expense, c: 'from-rose-500 to-orange-500', i: ArrowUpRight },
            { l: 'Lãi ròng', v: d.net, c: 'from-primary to-accent', i: Wallet },
            { l: 'Doanh thu 12 tháng', v: d.revenue_12m, c: 'from-deep to-primary', i: Wallet },
          ]
          return (
            <div className="space-y-4">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                {kp.map(k => (
                  <div key={k.l} className={`rounded-2xl p-4 text-white bg-gradient-to-br ${k.c} shadow-lg`}><k.i size={18} className="opacity-80" /><p className="text-xs opacity-90 mt-2">{k.l}</p><p className="text-lg md:text-xl font-bold">{short(k.v)}</p></div>
                ))}
              </div>
              <Card>
                <div className="flex justify-between text-sm mb-2"><span className="font-semibold">Ngưỡng 1 tỷ đồng/năm</span><span className="text-slate-500">{d.threshold_pct.toFixed(1)}%</span></div>
                <div className="h-3 rounded-full bg-slate-200 overflow-hidden"><div className={`h-full rounded-full ${pct > 85 ? 'bg-gradient-to-r from-amber-400 to-red-500' : 'bg-gradient-to-r from-primary to-accent'}`} style={{ width: pct + '%' }} /></div>
                <p className="text-xs text-slate-500 mt-2">{vnd(d.revenue_12m)} / 1.000.000.000 ₫</p>
              </Card>
              <Card>
                <h2 className="font-semibold mb-3">Thu chi theo tháng</h2>
                <div className="h-64"><ResponsiveContainer><BarChart data={d.monthly}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" /><XAxis dataKey="month" tick={{ fontSize: 11 }} tickFormatter={m => m.slice(5)} /><YAxis tick={{ fontSize: 11 }} tickFormatter={short} width={48} /><Tooltip formatter={v => vnd(Number(v))} /><Bar dataKey="income" name="Thu" fill="#2563EB" radius={[6, 6, 0, 0]} /><Bar dataKey="expense" name="Chi" fill="#06B6D4" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div>
              </Card>
              <Card><h2 className="font-semibold mb-2">Giao dịch gần đây</h2>{d.recent.length ? d.recent.map(t => <TxRow key={t.id} t={t} />) : <p className="text-sm text-slate-500">Chưa có giao dịch.</p>}</Card>
            </div>
          )
        }}
      </Page>
    </>
  )
}
