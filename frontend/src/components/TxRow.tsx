import { useT } from '../i18n'
import { ArrowDownLeft, ArrowUpRight, AlertTriangle } from 'lucide-react'
import { vnd, fdate, type Tx } from '../api'

export function TxRow({ t }: { t: Tx }) {
  const d = useT()
  return (
    <div className="flex items-center gap-3 py-2.5 border-b border-slate-100 last:border-0">
      <span className={`h-9 w-9 rounded-xl grid place-items-center shrink-0 ${t.direction === 'in' ? 'bg-emerald-50 text-emerald-700' : 'bg-rose-50 text-rose-700'}`}>{t.direction === 'in' ? <ArrowDownLeft size={18} /> : <ArrowUpRight size={18} />}</span>
      <div className="min-w-0 flex-1"><p className="text-sm font-medium truncate">{t.description}</p><p className="text-xs text-muted">{fdate(t.date)} · {t.category ? (d.common.cats[t.category] ?? t.category) : d.common.uncategorized}</p></div>
      {t.is_anomaly && <AlertTriangle size={16} className="text-amber-600" aria-label={d.common.anomaly} />}
      <span className={`text-sm font-semibold tabular-nums whitespace-nowrap ${t.direction === 'in' ? 'text-emerald-700' : 'text-rose-700'}`}>{t.direction === 'in' ? '+' : '−'}{vnd(t.amount)}</span>
    </div>
  )
}
