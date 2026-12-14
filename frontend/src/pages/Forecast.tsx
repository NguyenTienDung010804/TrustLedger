import { useState } from 'react'
import { Area, ComposedChart, CartesianGrid, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AlertTriangle, CheckCircle2 } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { short, vnd, fdate } from '../api'

interface F { points: { date: string; actual?: number; forecast?: number; low?: number; high?: number }[]; shortfall_date?: string | null; message: string }

export default function Forecast() {
  const [days, setDays] = useState(30)
  const f = useFetch<F>(`/forecast?days=${days}`)
  return (
    <>
      <PageTitle title="Dự báo dòng tiền" right={<div className="flex rounded-xl bg-white border p-1">{[30, 90].map(d => <button key={d} onClick={() => setDays(d)} className={`px-3 py-1 rounded-lg text-sm font-medium ${days === d ? 'bg-primary text-white' : 'text-slate-600'}`}>{d} ngày</button>)}</div>} />
      <Page f={f} skel={<Skeleton className="h-80" />}>
        {d => {
          const pts = d.points.map(p => ({ ...p, band: p.low != null && p.high != null ? [p.low, p.high] as [number, number] : undefined }))
          return (
            <div className="space-y-4">
              <div className={`rounded-2xl p-4 flex gap-3 items-start text-sm ${d.shortfall_date ? 'bg-amber-50 text-amber-800 border border-amber-200' : 'bg-emerald-50 text-emerald-800 border border-emerald-200'}`}>
                {d.shortfall_date ? <AlertTriangle size={20} /> : <CheckCircle2 size={20} />}
                <div><p className="font-semibold">{d.shortfall_date ? `Cảnh báo thiếu tiền ngày ${fdate(d.shortfall_date)}` : 'Dòng tiền ổn định'}</p><p>{d.message}</p></div>
              </div>
              <Card>
                <div className="h-80"><ResponsiveContainer><ComposedChart data={pts}>
                  <defs><linearGradient id="band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#06B6D4" stopOpacity=".35" /><stop offset="1" stopColor="#2563EB" stopOpacity=".1" /></linearGradient></defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={v => String(v).slice(5)} minTickGap={24} />
                  <YAxis tick={{ fontSize: 11 }} tickFormatter={short} width={48} />
                  <Tooltip formatter={(v) => Array.isArray(v) ? `${vnd(v[0])} – ${vnd(v[1])}` : vnd(Number(v))} />
                  <Area type="monotone" dataKey="band" name="Khoảng dự báo" stroke="none" fill="url(#band)" />
                  <Line type="monotone" dataKey="actual" name="Thực tế" stroke="#1E3A8A" strokeWidth={2} dot={false} />
                  <Line type="monotone" dataKey="forecast" name="Dự báo" stroke="#2563EB" strokeWidth={2} strokeDasharray="5 4" dot={false} />
                </ComposedChart></ResponsiveContainer></div>
              </Card>
            </div>
          )
        }}
      </Page>
    </>
  )
}
