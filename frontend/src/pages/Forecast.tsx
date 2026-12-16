import { useState } from 'react'
import { Area, ComposedChart, CartesianGrid, Line, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { AlertTriangle, CheckCircle2 } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Segmented } from '../components/ui'
import { short, vnd, fdate, fdateLong, parseDate } from '../api'
import { useT } from '../i18n'
import { getDict } from '../i18n/store'

interface Pt { date: string; actual?: number; forecast?: number; low?: number; high?: number }
interface F { points: Pt[]; shortfall_date?: string | null; message: string }
const tick = (v: string) => { const d = parseDate(String(v)); return isNaN(+d) ? v : `${d.getDate()}/${d.getMonth() + 1}` }

function Tip({ active, payload, label }: { active?: boolean; payload?: { payload: Pt }[]; label?: string }) {
  if (!active || !payload?.length) return null
  const p = payload[0].payload
  const tf = getDict().forecast
  const row = (c: string, l: string, v: string) => <div className="flex items-center gap-2"><span className="h-2 w-2 rounded-full" style={{ background: c }} /><span className="text-muted flex-1">{l}</span><span className="font-medium tabular-nums">{v}</span></div>
  return (
    <div className="card !rounded-xl px-3 py-2 text-xs space-y-1 min-w-52 shadow-lg">
      <p className="font-semibold">{fdateLong(String(label))}</p>
      {p.actual != null && row('#1E3A8A', tf.actual, vnd(p.actual))}
      {p.forecast != null && row('#2563EB', tf.forecast, vnd(p.forecast))}
      {p.low != null && p.high != null && row('#67E8F9', tf.bandShort, `${short(p.low)} - ${short(p.high)}`)}
    </div>
  )
}

export default function Forecast() {
  const [days, setDays] = useState(30)
  const f = useFetch<F>(`/forecast?days=${days}`)
  const t = useT(), tf = t.forecast
  return (
    <>
      <PageTitle title={tf.title} sub={tf.sub} right={<Segmented label={tf.range} value={days} onChange={setDays} options={[{ v: 30, l: t.common.days(30) }, { v: 90, l: t.common.days(90) }]} />} />
      <Page f={f} skel={<Skeleton className="h-80" />}>
        {d => {
          const pts = d.points.map(p => ({ ...p, band: p.low != null && p.high != null ? [p.low, p.high] as [number, number] : undefined }))
          const big = pts.length > 120
          return (
            <div className={`space-y-4 transition-opacity ${f.loading ? 'opacity-60' : ''}`}>
              <div role="status" className={`rounded-2xl p-4 flex gap-3 items-start text-sm ${d.shortfall_date ? 'bg-amber-50 text-amber-900 border border-amber-200' : 'bg-emerald-50 text-emerald-900 border border-emerald-200'}`}>
                {d.shortfall_date ? <AlertTriangle size={20} className="shrink-0" /> : <CheckCircle2 size={20} className="shrink-0" />}
                <div><p className="font-semibold">{d.shortfall_date ? tf.short(fdate(d.shortfall_date)) : tf.ok}</p><p>{d.message}</p></div>
              </div>
              <Card>
                <div className="flex flex-wrap gap-4 text-xs text-muted mb-3">
                  <span className="flex items-center gap-1.5"><span className="h-0.5 w-4 bg-deep" />{tf.actual}</span>
                  <span className="flex items-center gap-1.5"><span className="h-0.5 w-4 border-t-2 border-dashed border-primary" />{tf.forecast}</span>
                  <span className="flex items-center gap-1.5"><span className="h-2.5 w-4 rounded-sm bg-cyan-200" />{tf.band}</span>
                </div>
                <div className="h-80"><ResponsiveContainer><ComposedChart data={pts}>
                  <defs><linearGradient id="fc-band" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#06B6D4" stopOpacity=".35" /><stop offset="1" stopColor="#2563EB" stopOpacity=".08" /></linearGradient></defs>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#EEF2F7" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#64748B' }} tickFormatter={tick} minTickGap={24} axisLine={false} tickLine={false} />
                  <YAxis tick={{ fontSize: 11, fill: '#64748B' }} tickFormatter={short} width={56} axisLine={false} tickLine={false} />
                  <Tooltip content={<Tip />} />
                  <ReferenceLine y={0} stroke="#E11D48" strokeDasharray="4 4" />
                  {d.shortfall_date && <ReferenceLine x={d.shortfall_date} stroke="#D97706" label={{ value: tf.shortfall, fill: '#B45309', fontSize: 11, position: 'insideTopRight' }} />}
                  <Area type="monotone" dataKey="band" name={tf.band} stroke="none" fill="url(#fc-band)" isAnimationActive={!big} />
                  <Line type="monotone" dataKey="actual" name={tf.actual} stroke="#1E3A8A" strokeWidth={2} dot={false} isAnimationActive={!big} />
                  <Line type="monotone" dataKey="forecast" name={tf.forecast} stroke="#2563EB" strokeWidth={2} strokeDasharray="5 4" dot={false} isAnimationActive={!big} />
                </ComposedChart></ResponsiveContainer></div>
              </Card>
            </div>
          )
        }}
      </Page>
    </>
  )
}
