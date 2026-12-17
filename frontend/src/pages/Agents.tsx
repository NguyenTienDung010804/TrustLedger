import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Bot, Play, AlertTriangle, CheckCircle2, Send } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Segmented, Badge, invalidate } from '../components/ui'
import { api, ApiError, vnd, fdate, fdatetime, fmonthLong, pct } from '../api'
import { useT } from '../i18n'
import { getLang } from '../i18n/store'

interface Status { ai: { enabled: boolean; providers: string[]; model: string | null } }
interface Action { code: string; to: string; text: string }
interface CashResult {
  as_of: string
  reconciliation: { status: string; verified_pct: number; anomalies: number; transactions_90d: number }
  receivables: { count: number; amount: number; aging: { '0_30': number; '31_60': number }; items: { id: number; date: string; amount: number; description: string; days: number }[] }
  forecast: { end_balance: number; min_balance: number; min_date: string | null; balance_estimated: boolean }
  alert: { level: string; text: string } | null
  missing_months: string[]
  actions: Action[]
  summary: { text: string; source: 'llm' | 'template' }
}
interface JobOut { id: number; status: string; finished_at: string | null; error: string | null; result: CashResult | null }
interface TaxRow { month: string; revenue: number; vat: number; pit: number; total: number; evidence_count: number; evidence_link: string }
interface Tax {
  rate: { vat: number; pit: number }; threshold: { value: number }; exempt: boolean; rows: TaxRow[]
  totals: { revenue: number; vat: number; pit: number; total: number }
  flags: { code: string; level: string; text: string }[]
  deadlines: { id: string; period: string; due: string; kind: string; source: string; needs_verification: boolean }[]
  draft: Record<string, string | number>; disclaimer: string
}
interface Answer { answer: string; citations: { id: string; source: string }[]; disclaimer: string; source: string }

export default function Agents() {
  const ta = useT().agents
  const st = useFetch<Status>('/agents/status')
  const [tab, setTab] = useState<'cash' | 'tax'>('cash')
  const on = st.data?.ai.enabled
  return (
    <>
      <PageTitle title={ta.title} sub={ta.sub} right={st.data && <Badge tone={on ? 'success' : 'neutral'}><Bot size={12} />{on ? ta.aiOn : ta.aiOff}</Badge>} />
      <div className="mb-4"><Segmented label={ta.title} value={tab} onChange={setTab} options={[{ v: 'cash', l: ta.tabCash }, { v: 'tax', l: ta.tabTax }]} /></div>
      {tab === 'cash' ? <CashAgent /> : <TaxAgent />}
    </>
  )
}

function CashAgent() {
  const ta = useT().agents
  const f = useFetch<{ last: JobOut | null }>('/agents/cashflow')
  const [busy, setBusy] = useState(false); const [err, setErr] = useState('')
  const run = async () => {
    setBusy(true); setErr('')
    try { const j = await api<JobOut>('/agents/cashflow/run', { body: { lang: getLang() } }); invalidate('/agents/cashflow'); f.setData({ last: j }) }
    catch (e) { setErr(e instanceof ApiError ? e.message : String(e)) }
    finally { setBusy(false) }
  }
  return (
    <Page f={f} skel={<Skeleton className="h-64" />}>{d => {
      const r = d.last?.result
      return (
        <div className="space-y-4">
          <Card className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted">{d.last?.finished_at ? ta.lastRun(fdatetime(d.last.finished_at)) : ta.never}</p>
            <button className="btn btn-primary" onClick={run} disabled={busy}><Play size={16} />{busy ? ta.running : ta.run}</button>
            {err && <p role="alert" className="w-full text-sm text-rose-700">{err}</p>}
          </Card>
          {!r ? <Card><p className="text-sm text-muted">{ta.runHint}</p></Card> : (
            <>
              <Card>
                <div className="flex items-center justify-between mb-2"><h2 className="font-semibold">{ta.summary}</h2><Badge tone={r.summary.source === 'llm' ? 'primary' : 'neutral'}>{r.summary.source === 'llm' ? ta.byLlm : ta.byTpl}</Badge></div>
                <p className="text-sm leading-relaxed">{r.summary.text}</p>
              </Card>
              <div className={`card p-4 flex gap-2 items-start ${r.alert ? 'border-amber-300 bg-amber-50' : ''}`} role={r.alert ? 'alert' : undefined}>
                {r.alert ? <AlertTriangle size={18} className="text-amber-600 shrink-0" /> : <CheckCircle2 size={18} className="text-emerald-600 shrink-0" />}
                <p className="text-sm">{r.alert ? r.alert.text : ta.noAlert}</p>
              </div>
              <div className="grid md:grid-cols-3 gap-4">
                <Card>
                  <h3 className="font-semibold mb-1">{ta.recon}</h3>
                  <Badge tone={r.reconciliation.status === 'ok' ? 'success' : 'warning'}>{ta.status[r.reconciliation.status] ?? r.reconciliation.status}</Badge>
                  <p className="text-sm mt-2">{ta.reconPct(pct(r.reconciliation.verified_pct))}</p>
                  <p className="text-sm text-muted">{ta.anomalies(r.reconciliation.anomalies)}</p>
                </Card>
                <Card>
                  <h3 className="font-semibold mb-1">{ta.forecast}</h3>
                  <p className="text-sm">{ta.endBal}: <strong className="tabular-nums">{vnd(r.forecast.end_balance)}</strong></p>
                  <p className="text-sm">{ta.minBal}: <span className="tabular-nums">{vnd(r.forecast.min_balance)}</span>{r.forecast.min_date && ` (${fdate(r.forecast.min_date)})`}</p>
                  {r.forecast.balance_estimated && <p className="text-xs text-muted mt-1">{ta.estimated}</p>}
                </Card>
                <Card>
                  <h3 className="font-semibold mb-1">{ta.missing}</h3>
                  <p className="text-sm">{r.missing_months.length ? r.missing_months.map(fmonthLong).join(', ') : ta.none}</p>
                </Card>
              </div>
              <Card>
                <h3 className="font-semibold mb-1">{ta.receivables} ({r.receivables.count}, {vnd(r.receivables.amount)})</h3>
                <p className="text-xs text-muted mb-2">{ta.aging(vnd(r.receivables.aging['0_30']), vnd(r.receivables.aging['31_60']))}</p>
                <ul className="divide-y divide-slate-100 text-sm">{r.receivables.items.map(i => (
                  <li key={i.id} className="py-1.5 flex justify-between gap-3"><span className="truncate">{fdate(i.date)} · {i.description}</span><span className="tabular-nums whitespace-nowrap">{vnd(i.amount)}</span></li>
                ))}</ul>
              </Card>
              <Card>
                <h3 className="font-semibold mb-2">{ta.actions}</h3>
                <ul className="space-y-2">{r.actions.map(a => (
                  <li key={a.code} className="flex items-center justify-between gap-3 text-sm"><span>{a.text}</span><Link to={a.to} className="btn btn-ghost">{ta.open}</Link></li>
                ))}</ul>
              </Card>
            </>
          )}
        </div>
      )
    }}</Page>
  )
}

function TaxAgent() {
  const ta = useT().agents
  const now = new Date().getFullYear()
  const [year, setYear] = useState(now); const [period, setPeriod] = useState('year')
  const f = useFetch<Tax>(`/agents/tax?year=${year}&period=${period}&lang=${getLang()}`)
  const [q, setQ] = useState(''); const [ans, setAns] = useState<Answer | null>(null); const [busy, setBusy] = useState(false); const [err, setErr] = useState('')
  const ask = async (e: FormEvent) => {
    e.preventDefault(); if (q.trim().length < 2 || busy) return
    setBusy(true); setErr('')
    try { setAns(await api<Answer>('/agents/tax/ask', { body: { question: q.trim(), lang: getLang() } })) }
    catch (x) { setErr(x instanceof ApiError ? x.message : ta.askErr) }
    finally { setBusy(false) }
  }
  return (
    <div className="space-y-4">
      <Card className="flex flex-wrap gap-3 items-end">
        <label className="text-sm">{ta.year}
          <select className="input mt-1 block" value={year} onChange={e => setYear(+e.target.value)}>{[now, now - 1, now - 2].map(y => <option key={y} value={y}>{y}</option>)}</select>
        </label>
        <label className="text-sm">{ta.period}
          <select className="input mt-1 block" value={period} onChange={e => setPeriod(e.target.value)}>{Object.entries(ta.periods).map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select>
        </label>
      </Card>
      <Page f={f} skel={<Skeleton className="h-64" />}>{d => (
        <>
          <Card>
            <h2 className="font-semibold">{ta.estimate}</h2>
            <p className="text-xs text-muted">{ta.rate(d.rate.vat, d.rate.pit)} · {ta.threshold(vnd(d.threshold.value))}</p>
            {d.exempt && <p className="text-sm mt-1 text-emerald-700">{ta.exempt}</p>}
            <div className="overflow-x-auto"><table className="w-full text-sm tabular-nums mt-2">
              <thead><tr className="text-left text-muted border-b"><th className="py-2">{ta.month}</th><th className="text-right">{ta.revenue}</th><th className="text-right">{ta.vat}</th><th className="text-right">{ta.pit}</th><th className="text-right">{ta.evidence}</th></tr></thead>
              <tbody>{d.rows.map(r => <tr key={r.month} className="border-b border-slate-100"><td className="py-1.5">{fmonthLong(r.month)}</td><td className="text-right">{vnd(r.revenue)}</td><td className="text-right">{vnd(r.vat)}</td><td className="text-right">{vnd(r.pit)}</td><td className="text-right"><Link className="text-primary underline" to={r.evidence_link}>{r.evidence_count}</Link></td></tr>)}</tbody>
              <tfoot><tr className="font-bold"><td className="py-2">{ta.total}</td><td className="text-right">{vnd(d.totals.revenue)}</td><td className="text-right">{vnd(d.totals.vat)}</td><td className="text-right">{vnd(d.totals.pit)}</td><td /></tr></tfoot>
            </table></div>
            <p className="text-xs text-muted mt-2">{d.disclaimer}</p>
          </Card>
          {d.flags.length > 0 && <Card><h3 className="font-semibold mb-2">{ta.flags}</h3><ul className="space-y-1 text-sm">{d.flags.map(x => <li key={x.code} className="flex gap-2"><AlertTriangle size={16} className={x.level === 'high' ? 'text-rose-600' : 'text-amber-600'} />{x.text}</li>)}</ul></Card>}
          <div className="grid md:grid-cols-2 gap-4">
            <Card>
              <h3 className="font-semibold mb-2">{ta.deadlines}</h3>
              <ul className="text-sm divide-y divide-slate-100">{d.deadlines.map(x => <li key={x.id} className="py-1.5 flex justify-between gap-2"><span>{x.kind === 'annual' ? ta.annual : ta.quarterly} {x.period}</span><span className="tabular-nums">{fdate(x.due)}{x.needs_verification && <Badge tone="warning" className="ml-2">{ta.verify}</Badge>}</span></li>)}</ul>
            </Card>
            <Card>
              <h3 className="font-semibold mb-2">{ta.draft}</h3>
              <dl className="text-sm grid grid-cols-2 gap-x-3 gap-y-1">{Object.keys(ta.draftFields).map(k => (
                <div key={k} className="contents"><dt className="text-muted">{ta.draftFields[k]}</dt><dd className="tabular-nums">{['revenue', 'vat', 'pit', 'total'].includes(k) ? vnd(Number(d.draft[k])) : String(d.draft[k] ?? '')}</dd></div>
              ))}</dl>
            </Card>
          </div>
        </>
      )}</Page>
      <Card>
        <h3 className="font-semibold mb-2">{ta.ask}</h3>
        <form onSubmit={ask} className="flex flex-col sm:flex-row gap-2">
          <input className="input flex-1" value={q} onChange={e => setQ(e.target.value)} placeholder={ta.askPh} aria-label={ta.ask} maxLength={1000} />
          <button className="btn btn-primary" disabled={busy}><Send size={16} />{ta.askBtn}</button>
        </form>
        {err && <p role="alert" className="text-sm text-rose-700 mt-2">{err}</p>}
        {ans && <div className="mt-3 text-sm space-y-2" aria-live="polite">
          <p className="leading-relaxed">{ans.answer}</p>
          <p className="text-xs text-muted">{ta.citations}: {ans.citations.map(c => /^https?:\/\//i.test(String(c.source || '')) ? <a key={c.id} href={c.source} target="_blank" rel="noopener noreferrer" className="underline mr-2">[{c.id}]</a> : <span key={c.id} className="mr-2" title={String(c.source || '')}>[{c.id}]</span>)}</p>
          <p className="text-xs text-muted">{ans.disclaimer}</p>
        </div>}
      </Card>
    </div>
  )
}
