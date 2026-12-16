import { useT } from '../i18n'
import { getDict } from '../i18n/store'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { fmonth, fmonthLong, short, vnd } from '../api'

export type Month = { month: string; income: number; expense: number }
const C = { in: '#059669', out: '#CBD5E1' }

function Tip({ active, payload, label }: { active?: boolean; payload?: { payload: Month }[]; label?: string }) {
  if (!active || !payload?.length) return null
  const m = payload[0].payload
  const t = getDict()
  const row = (c: string, l: string, v: number) => <div className="flex items-center gap-2"><span className="h-2 w-2 rounded-full" style={{ background: c }} /><span className="text-muted flex-1">{l}</span><span className="font-medium tabular-nums">{vnd(v)}</span></div>
  return (
    <div className="card !rounded-xl px-3 py-2 text-xs space-y-1 min-w-48 shadow-lg">
      <p className="font-semibold text-slate-800">{fmonthLong(String(label))}</p>
      {row(C.in, t.common.income, m.income)}{row('#94A3B8', t.common.expense, m.expense)}{row(m.income - m.expense >= 0 ? '#2563EB' : '#E11D48', t.common.net, m.income - m.expense)}
    </div>
  )
}

export default function MonthlyChart({ data, title }: { data: Month[]; title?: string }) {
  const t = useT()
  const net = data.reduce((s, m) => s + m.income - m.expense, 0)
  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-2 mb-3">
        <div><h2 className="text-base font-semibold">{title ?? t.chart.title}</h2><p className="text-sm text-muted">{net >= 0 ? t.chart.profit : t.chart.loss} · {t.chart.months(data.length)}: <span className={`font-semibold tabular-nums ${net >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>{short(Math.abs(net))}</span></p></div>
        <div className="flex gap-3 text-xs text-muted"><span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: C.in }} />{t.common.income}</span><span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-sm" style={{ background: C.out }} />{t.common.expense}</span></div>
      </div>
      <div className="h-64">
        <ResponsiveContainer>
          <BarChart data={data} barCategoryGap="28%">
            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#EEF2F7" />
            <XAxis dataKey="month" tick={{ fontSize: 11, fill: '#64748B' }} tickFormatter={fmonth} axisLine={false} tickLine={false} />
            <YAxis tick={{ fontSize: 11, fill: '#64748B' }} tickFormatter={short} width={56} axisLine={false} tickLine={false} />
            <Tooltip content={<Tip />} cursor={{ fill: 'rgba(37,99,235,.06)' }} />
            <Bar dataKey="income" name={t.common.income} fill={C.in} radius={[6, 6, 0, 0]} maxBarSize={28} />
            <Bar dataKey="expense" name={t.common.expense} fill={C.out} radius={[6, 6, 0, 0]} maxBarSize={28} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
