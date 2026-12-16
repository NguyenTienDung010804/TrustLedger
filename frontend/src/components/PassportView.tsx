import { useState, type FormEvent, type ReactNode } from 'react'
import { BadgeCheck, CalendarClock, ChevronDown, Copy, Download, ExternalLink, FileText, Fingerprint, Lightbulb, Printer, Scale, ShieldAlert, ShieldCheck } from 'lucide-react'
import { Card, Grade, Button, Badge, Hint, TierChip, useToast } from './ui'
import MonthlyChart, { type Month } from './MonthlyChart'
import { api, downloadFile, fdate, fdatetime, fmonthLong, num, num1, num2, pct, short, vnd } from '../api'
import { useI18n, useT, type Lang } from '../i18n'
import { CreditSections, IntegrityChip, type CreditSummary } from './Credit'
import { CicBadge, CicBlock, CicCard } from './Cic'

/* ---------- API types (every new field optional: backend may lag) ---------- */
export interface EvidenceSource { kind: string; label?: string; tier?: string; weight?: number; tx_count?: number; amount_share_pct?: number; rationale?: string }
export interface Evidence { score?: number; grade?: string; level?: string; coverage_pct?: number; sources?: EvidenceSource[]; notes?: string[] }
export interface Metrics {
  months_of_data?: number; revenue_12m?: number; expense_12m?: number; net_12m?: number; avg_monthly_revenue?: number; avg_monthly_net?: number
  margin_pct?: number; revenue_cv_pct?: number; growth_3m_pct?: number; anomaly_pct?: number; cash_buffer_days?: number | null; max_monthly_drawdown?: number | null; dscr_at_limit?: number | null
}
export interface Pillar { key: string; name: string; score: number; max: number; weight_pct?: number; reason?: string }
export interface PassportDoc { id?: string; issued_at?: string; valid_until?: string; sha256?: string; verify_url?: string }
export interface P extends Omit<CreditSummary, 'evidence' | 'document' | 'score' | 'grade' | 'suggested_limit'> {
  business?: { name?: string; tax_code?: string; industry?: string }
  score?: number; grade?: string; revenue_12m?: number; avg_monthly_net?: number; reasons?: string[]; suggested_limit?: number
  evidence?: Evidence; metrics?: Metrics; pillars?: Pillar[]; monthly?: (Month & { net?: number })[]; document?: PassportDoc; methodology_version?: string
}

const levelKey = (s?: number) => s == null ? null : s >= 80 ? 'high' : s >= 60 ? 'moderate' : s >= 40 ? 'low' : 'insufficient'
const levelTone = { high: 'success', moderate: 'primary', low: 'warning', insufficient: 'danger' } as const
export const verifyUrl = (d?: PassportDoc) => d?.verify_url || (d?.id ? `${location.origin}/verify/${encodeURIComponent(d.id)}` : '')
const isExpired = (d?: PassportDoc) => !!d?.valid_until && +new Date(d.valid_until) < Date.now()

const SectionTitle = ({ icon, title, sub, right }: { icon?: ReactNode; title: string; sub?: string; right?: ReactNode }) => (
  <div className="flex flex-wrap items-start justify-between gap-2 mb-4">
    <div className="min-w-0"><h2 className="text-base font-semibold text-deep flex items-center gap-2">{icon}{title}</h2>{sub && <p className="text-xs text-muted mt-0.5">{sub}</p>}</div>
    {right}
  </div>
)

const Bar = ({ v, cls = 'bg-gradient-to-r from-accent to-primary', label }: { v: number; cls?: string; label?: string }) => (
  <div className="h-2 rounded-full bg-slate-100 overflow-hidden" role="progressbar" aria-label={label} aria-valuenow={Math.round(v)} aria-valuemin={0} aria-valuemax={100}>
    <div className={`h-full rounded-full bar-grow ${cls}`} style={{ width: `${Math.max(0, Math.min(100, v))}%` }} />
  </div>
)

/* ---------- Hero ---------- */
function Hero({ p }: { p: P }) {
  const t = useT(), tp = t.passport
  const doc = p.document, ev = p.evidence, lk = levelKey(ev?.score), exp = isExpired(doc)
  return (
    <div className="relative overflow-hidden rounded-3xl text-white bg-gradient-to-br from-deep via-primary to-accent shadow-xl fade-in">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_90%_0%,rgba(255,255,255,.18),transparent_45%)]" aria-hidden />
      <div className="relative p-5 md:p-7">
        <div className="flex justify-between items-start gap-4">
          <div className="min-w-0">
            <p className="text-[11px] tracking-[.14em] font-semibold opacity-85">{tp.eyebrow}</p>
            <h2 className="text-xl md:text-2xl font-semibold mt-1 break-words">{p.business?.name ?? '-'}</h2>
            <p className="text-xs opacity-85 mt-0.5">{tp.taxCode} {p.business?.tax_code ?? '-'}{p.business?.industry ? ` · ${p.business.industry}` : ''}</p>
            <div className="flex flex-wrap gap-1.5 mt-3">
              {doc?.valid_until && <span className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full ${exp ? 'bg-rose-500/90' : 'bg-emerald-500/90'}`}>{exp ? <ShieldAlert size={12} /> : <BadgeCheck size={12} />}{exp ? tp.expired : tp.valid}</span>}
              {(p.integrity || p.status) && <IntegrityChip p={p} dark />}
              <CicBadge cic={p.cic} />
              {doc?.sha256 && <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white/20"><Fingerprint size={12} />{tp.verifiable} · SHA-256</span>}
            </div>
          </div>
          <div className="text-center shrink-0">
            <Grade g={p.grade} size="h-16 w-16 md:h-20 md:w-20 text-4xl md:text-5xl ring-4 ring-white/30 shadow-lg" />
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-6">
          <div className="rounded-2xl bg-white/12 ring-1 ring-white/15 p-3">
            <p className="text-[11px] opacity-80">{tp.score}</p>
            <p className="text-3xl font-bold tabular-nums leading-tight">{p.score == null ? '-' : Math.round(p.score)}<span className="text-sm font-medium opacity-70">/100</span></p>
          </div>
          <div className="rounded-2xl bg-white/12 ring-1 ring-white/15 p-3">
            <p className="text-[11px] opacity-80">{tp.evidenceGrade}</p>
            <p className="text-3xl font-bold tabular-nums leading-tight">{ev?.score == null ? '-' : Math.round(ev.score)}<span className="text-sm font-medium opacity-70">/100</span></p>
            {lk && <p className="text-[11px] font-semibold opacity-90">{ev?.grade ? `${ev.grade} · ` : ''}{tp.levels[lk]}</p>}
          </div>
          <div className="col-span-2 rounded-2xl bg-white p-3 text-deep shadow-sm">
            <p className="text-[11px] text-slate-500 font-medium">{tp.limit}</p>
            <p className="text-2xl md:text-3xl font-bold tabular-nums leading-tight break-all">{vnd(p.suggested_limit)}</p>
            {p.metrics?.dscr_at_limit != null && <p className={`text-[11px] font-semibold ${p.metrics.dscr_at_limit < 1.25 ? 'text-rose-600' : 'text-emerald-700'}`}>DSCR {num2(p.metrics.dscr_at_limit)}{p.metrics.dscr_at_limit < 1.25 ? ` · ${tp.dscrLow}` : ''}</p>}
          </div>
        </div>

        <dl className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-x-4 gap-y-2 text-xs border-t border-white/20 pt-4">
          <div><dt className="opacity-75">{tp.docId}</dt><dd className="font-mono font-semibold break-all">{doc?.id ?? '-'}</dd></div>
          <div><dt className="opacity-75">{tp.issued}</dt><dd className="font-semibold tabular-nums">{doc?.issued_at ? fdatetime(doc.issued_at) : '-'}</dd></div>
          <div><dt className="opacity-75">{tp.validUntil}</dt><dd className="font-semibold tabular-nums">{doc?.valid_until ? fdate(doc.valid_until) : '-'}</dd></div>
          <div><dt className="opacity-75">{tp.rev12}</dt><dd className="font-semibold tabular-nums">{vnd(p.metrics?.revenue_12m ?? p.revenue_12m)}</dd></div>
        </dl>
      </div>
    </div>
  )
}

/* ---------- Actions ---------- */
function Actions({ p, pdfPath }: { p: P; pdfPath: string }) {
  const t = useT(), tp = t.passport, toast = useToast()
  const [busy, setBusy] = useState<Lang | null>(null)
  const id = p.document?.id ?? 'draft', url = verifyUrl(p.document)
  const dl = async (l: Lang) => {
    setBusy(l)
    try { await downloadFile(`${pdfPath}${pdfPath.includes('?') ? '&' : '?'}lang=${l}`, `TrustLedger-Passport-${id}-${l}.pdf`); toast(tp.pdfOk) }
    catch (e) { toast((e as Error).message, false) } finally { setBusy(null) }
  }
  const copy = async () => {
    try { await navigator.clipboard.writeText(url); toast(t.common.copied) } catch { toast(t.common.copyFail, false) }
  }
  return (
    <div role="toolbar" aria-label={tp.actions} className="no-print flex flex-wrap gap-2">
      <Button onClick={() => dl('vi')} loading={busy === 'vi'} disabled={!!busy} className="flex-1 sm:flex-none" lang="vi"><Download size={16} />{busy === 'vi' ? tp.pdfBusy : tp.pdfVi}</Button>
      <Button onClick={() => dl('en')} loading={busy === 'en'} disabled={!!busy} className="flex-1 sm:flex-none" lang="en"><Download size={16} />{busy === 'en' ? tp.pdfBusy : tp.pdfEn}</Button>
      {url && <button className="btn btn-ghost" onClick={copy}><Copy size={16} />{tp.copyLink}</button>}
      {url && <a className="btn btn-ghost" href={url} target="_blank" rel="noopener noreferrer"><ExternalLink size={16} />{tp.openVerify}</a>}
      <button className="btn btn-ghost" onClick={() => window.print()} aria-label={tp.print}><Printer size={16} /><span className="hidden sm:inline">{tp.print}</span></button>
    </div>
  )
}

/* ---------- Metrics ---------- */
const MONEY = ['revenue_12m', 'expense_12m', 'net_12m', 'avg_monthly_revenue', 'avg_monthly_net', 'max_monthly_drawdown']
const ORDER: (keyof Metrics)[] = ['revenue_12m', 'avg_monthly_revenue', 'avg_monthly_net', 'margin_pct', 'expense_12m', 'net_12m', 'growth_3m_pct', 'revenue_cv_pct', 'months_of_data', 'cash_buffer_days', 'max_monthly_drawdown', 'anomaly_pct', 'dscr_at_limit']
function MetricsGrid({ m }: { m: Metrics }) {
  const t = useT(), tp = t.passport
  const fmt = (k: keyof Metrics, v: number | null | undefined): { text: string; tone?: string } => {
    if (v == null || !isFinite(v)) return { text: '-' }
    if (MONEY.includes(k)) return { text: vnd(v), tone: v < 0 ? 'text-rose-700' : undefined }
    if (k === 'months_of_data') return { text: `${num(v)}/12`, tone: v < 3 ? 'text-amber-700' : undefined }
    if (k === 'cash_buffer_days') return { text: t.common.days(Math.round(v)) }
    if (k === 'dscr_at_limit') return { text: num2(v), tone: v < 1.25 ? 'text-rose-700' : 'text-emerald-700' }
    if (k === 'growth_3m_pct') return { text: (v > 0 ? '+' : '') + pct(v), tone: v < 0 ? 'text-rose-700' : 'text-emerald-700' }
    if (k === 'revenue_cv_pct') return { text: pct(v), tone: v > 50 ? 'text-amber-700' : undefined }
    if (k === 'anomaly_pct') return { text: pct(v), tone: v > 5 ? 'text-amber-700' : undefined }
    return { text: pct(v) }
  }
  const keys = ORDER.filter(k => k in m)
  return (
    <Card>
      <SectionTitle title={tp.metricsTitle} sub={tp.metricsSub} />
      <dl className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        {keys.map(k => {
          const [label, help] = tp.m[k] ?? [k, '']
          const f = fmt(k, m[k])
          return (
            <div key={k} className="rounded-xl bg-slate-50 ring-1 ring-slate-100 p-3 min-w-0">
              <dt className="flex items-start gap-1 text-xs text-slate-600 leading-snug"><span className="flex-1">{label}</span>{help && <Hint text={help} label={`${label}: ${help}`} />}</dt>
              <dd className={`mt-1 text-base md:text-lg font-semibold tabular-nums truncate ${f.tone ?? 'text-slate-900'}`} title={f.text}>
                {MONEY.includes(k) && m[k] != null ? <><span className="md:hidden">{short(m[k] as number)}</span><span className="hidden md:inline">{f.text}</span></> : f.text}
              </dd>
            </div>
          )
        })}
      </dl>
    </Card>
  )
}

/* ---------- Monthly ---------- */
function Monthly({ data }: { data: (Month & { net?: number })[] }) {
  const t = useT(), tp = t.passport
  const [open, setOpen] = useState(false)
  const tot = data.reduce((a, m) => ({ i: a.i + m.income, e: a.e + m.expense }), { i: 0, e: 0 })
  return (
    <Card>
      <MonthlyChart data={data} title={tp.monthlyTitle} />
      <button className="no-print mt-3 inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline" aria-expanded={open} onClick={() => setOpen(o => !o)}>
        <ChevronDown size={16} className={`transition-transform ${open ? 'rotate-180' : ''}`} />{open ? tp.hideTable : tp.showTable}
      </button>
      <div className={`${open ? 'block' : 'hidden'} print:block mt-3 overflow-x-auto`}>
        <table className="w-full text-sm tabular-nums min-w-[480px]">
          <thead><tr className="text-left border-b border-slate-200"><th className="label py-2">{tp.month}</th><th className="label text-right">{t.common.income}</th><th className="label text-right">{t.common.expense}</th><th className="label text-right">{t.common.net}</th></tr></thead>
          <tbody>{data.map(m => { const n = m.net ?? m.income - m.expense; return (
            <tr key={m.month} className="border-b border-slate-100"><td className="py-1.5">{fmonthLong(m.month)}</td><td className="text-right">{vnd(m.income)}</td><td className="text-right">{vnd(m.expense)}</td><td className={`text-right font-medium ${n < 0 ? 'text-rose-700' : 'text-emerald-700'}`}>{vnd(n)}</td></tr>) })}</tbody>
          <tfoot><tr className="font-semibold"><td className="py-2">{tp.total}</td><td className="text-right">{vnd(tot.i)}</td><td className="text-right">{vnd(tot.e)}</td><td className="text-right">{vnd(tot.i - tot.e)}</td></tr></tfoot>
        </table>
      </div>
    </Card>
  )
}

/* ---------- Pillars ---------- */
function Pillars({ items }: { items: Pillar[] }) {
  const tp = useT().passport
  return (
    <Card>
      <SectionTitle title={tp.pillarsTitle} />
      <ul className="space-y-4">
        {items.map(p => (
          <li key={p.key}>
            <div className="flex items-center justify-between gap-2 text-sm">
              <span className="font-medium min-w-0">{p.name}</span>
              <span className="flex items-center gap-2 shrink-0">{p.weight_pct != null && <Badge>{tp.weight} {num1(p.weight_pct, 0)}%</Badge>}<span className="text-muted tabular-nums">{num1(p.score)}/{p.max}</span></span>
            </div>
            <div className="mt-1.5"><Bar v={p.max ? (p.score / p.max) * 100 : 0} label={p.name} /></div>
            {p.reason && <p className="text-xs text-muted mt-1">{p.reason}</p>}
          </li>
        ))}
      </ul>
    </Card>
  )
}

/* ---------- Evidence ---------- */
const tierBar: Record<string, string> = { A: 'bg-emerald-600', B: 'bg-sky-600', C: 'bg-amber-500', D: 'bg-slate-400' }
function EvidenceSection({ ev }: { ev: Evidence }) {
  const t = useT(), tp = t.passport
  const lk = levelKey(ev.score)
  const sources = ev.sources ?? []
  const mix: Record<string, number> = { A: 0, B: 0, C: 0, D: 0 }
  sources.forEach(s => { const k = (s.tier ?? 'D').charAt(0); mix[k] = (mix[k] ?? 0) + (s.amount_share_pct ?? 0) })
  const mixTotal = Object.values(mix).reduce((a, b) => a + b, 0)
  const cov = ev.coverage_pct ?? 0
  return (
    <Card>
      <SectionTitle icon={<ShieldCheck size={18} className="text-primary" />} title={tp.evTitle} sub={tp.evSub} />
      <div className="grid md:grid-cols-3 gap-4">
        <div className="rounded-2xl bg-slate-50 ring-1 ring-slate-100 p-4 flex items-center gap-4">
          <div className="relative h-20 w-20 shrink-0">
            <svg viewBox="0 0 36 36" className="h-20 w-20 -rotate-90" aria-hidden>
              <circle cx="18" cy="18" r="15.9" fill="none" stroke="#E2E8F0" strokeWidth="3.2" />
              <circle cx="18" cy="18" r="15.9" fill="none" stroke="url(#evg)" strokeWidth="3.2" strokeLinecap="round" strokeDasharray={`${Math.max(0, Math.min(100, ev.score ?? 0))} 100`} className="gauge-arc" />
              <defs><linearGradient id="evg"><stop offset="0" stopColor="#06B6D4" /><stop offset="1" stopColor="#1E3A8A" /></linearGradient></defs>
            </svg>
            <span className="absolute inset-0 grid place-items-center text-xl font-bold text-deep tabular-nums">{ev.score == null ? '-' : Math.round(ev.score)}</span>
          </div>
          <div className="min-w-0">
            <p className="text-xs text-muted">{tp.evScore}</p>
            <div className="flex items-center gap-2 mt-1">{ev.grade && <Grade g={ev.grade} size="h-8 w-8 text-base" />}{lk && <Badge tone={levelTone[lk as keyof typeof levelTone]}>{tp.levels[lk]}</Badge>}</div>
          </div>
        </div>
        <div className="rounded-2xl bg-slate-50 ring-1 ring-slate-100 p-4">
          <p className="text-xs text-muted flex items-center gap-1"><span className="flex-1">{tp.coverage}</span><Hint text={tp.coverageHint} label={tp.coverageHint} /></p>
          <p className="text-2xl font-bold tabular-nums text-deep mt-1">{pct(cov, 0)}</p>
          <div className="mt-2 relative"><Bar v={cov} cls={cov >= 80 ? 'bg-emerald-600' : cov >= 50 ? 'bg-sky-600' : 'bg-amber-500'} label={tp.coverage} /><span className="absolute top-[-3px] h-3.5 w-0.5 bg-slate-500" style={{ left: '80%' }} aria-hidden /></div>
          <p className="text-[11px] text-muted mt-1 text-right">80%</p>
        </div>
        <div className="rounded-2xl bg-slate-50 ring-1 ring-slate-100 p-4">
          <p className="text-xs text-muted">{tp.mix}</p>
          <div className="mt-3 flex h-3 rounded-full overflow-hidden bg-slate-200" aria-hidden>
            {mixTotal > 0 && (['A', 'B', 'C', 'D'] as const).map(k => mix[k] > 0 && <div key={k} className={`${tierBar[k]} bar-grow`} style={{ width: `${(mix[k] / mixTotal) * 100}%` }} title={`${k}: ${num1(mix[k])}%`} />)}
          </div>
          <ul className="mt-3 grid grid-cols-2 gap-1.5 text-xs">
            {(['A', 'B', 'C', 'D'] as const).map(k => <li key={k} className="flex items-center gap-1.5"><TierChip tier={k} /><span className="tabular-nums text-slate-700">{pct(mix[k], 0)}</span></li>)}
          </ul>
        </div>
      </div>

      {ev.score != null && ev.score < 40 && (
        <div role="alert" className="mt-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm p-3 flex gap-2"><ShieldAlert size={18} className="shrink-0" />{tp.insufficient}</div>
      )}

      <h3 className="text-sm font-semibold mt-5 mb-2">{tp.sources}</h3>
      {sources.length === 0 ? <p className="text-sm text-muted">{tp.noSources}</p> : (
        <>
          {/* desktop table */}
          <div className="hidden md:block overflow-x-auto">
            <table className="w-full text-sm">
              <thead><tr className="text-left border-b border-slate-200"><th className="label py-2 pr-2">{tp.tier}</th><th className="label pr-2">{tp.source}</th><th className="label text-right pr-3">{tp.weight}</th><th className="label text-right pr-3">{tp.txCount}</th><th className="label w-40">{tp.share}</th><th className="label">{tp.why}</th></tr></thead>
              <tbody>{sources.map((s, i) => (
                <tr key={`${s.kind}-${i}`} className="border-b border-slate-100 align-top">
                  <td className="py-2.5 pr-2"><TierChip tier={s.tier} title={tp.tiers[(s.tier ?? '').charAt(0)]?.[0]} /></td>
                  <td className="py-2.5 pr-2 font-medium">{s.label ?? s.kind}</td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{s.weight == null ? '-' : num2(s.weight)}</td>
                  <td className="py-2.5 pr-3 text-right tabular-nums">{num(s.tx_count)}</td>
                  <td className="py-2.5 pr-3"><div className="flex items-center gap-2"><div className="flex-1"><Bar v={s.amount_share_pct ?? 0} cls={tierBar[(s.tier ?? 'D').charAt(0)]} /></div><span className="tabular-nums text-xs w-10 text-right">{pct(s.amount_share_pct, 0)}</span></div></td>
                  <td className="py-2.5 text-xs text-slate-600 max-w-sm">{s.rationale}</td>
                </tr>))}</tbody>
            </table>
          </div>
          {/* mobile cards */}
          <ul className="md:hidden space-y-2">
            {sources.map((s, i) => (
              <li key={`${s.kind}-${i}`} className="rounded-xl ring-1 ring-slate-200 p-3">
                <div className="flex items-center gap-2"><TierChip tier={s.tier} /><span className="font-medium text-sm flex-1 min-w-0 truncate">{s.label ?? s.kind}</span><span className="text-xs text-muted tabular-nums">w {s.weight == null ? '-' : num2(s.weight)}</span></div>
                <div className="flex items-center gap-2 mt-2"><div className="flex-1"><Bar v={s.amount_share_pct ?? 0} cls={tierBar[(s.tier ?? 'D').charAt(0)]} /></div><span className="tabular-nums text-xs">{pct(s.amount_share_pct, 0)} · {num(s.tx_count)} {tp.txCount}</span></div>
                {s.rationale && <p className="text-xs text-slate-600 mt-2">{s.rationale}</p>}
              </li>
            ))}
          </ul>
        </>
      )}

      <details className="group mt-4 rounded-xl bg-slate-50 ring-1 ring-slate-100">
        <summary className="cursor-pointer list-none flex items-center gap-2 p-3 text-sm font-medium"><ChevronDown size={16} className="transition-transform group-open:rotate-180" />{tp.tier} A-D</summary>
        <ul className="px-3 pb-3 space-y-2">
          {(['A', 'B', 'C', 'D'] as const).map(k => <li key={k} className="flex gap-2 text-xs"><TierChip tier={k} /><span><span className="font-semibold text-slate-800">{tp.tiers[k][0]}.</span> <span className="text-slate-600">{tp.tiers[k][1]}</span></span></li>)}
        </ul>
      </details>

      {(ev.notes?.length ?? 0) > 0 && (
        <div className="mt-4"><h3 className="text-sm font-semibold mb-1.5">{tp.notes}</h3><ul className="list-disc pl-5 text-sm space-y-1 text-slate-700">{ev.notes!.map((n, i) => <li key={i}>{n}</li>)}</ul></div>
      )}
    </Card>
  )
}

function Improve() {
  const tp = useT().passport
  return (
    <Card className="no-print bg-gradient-to-br from-blue-50/60 to-white">
      <SectionTitle icon={<Lightbulb size={18} className="text-amber-500" />} title={tp.howImprove} />
      <ol className="list-decimal pl-5 text-sm space-y-1 text-slate-700">{tp.improve.map(s => <li key={s}>{s}</li>)}</ol>
    </Card>
  )
}

/* ---------- Methodology & legal ---------- */
function Legal({ p }: { p: P }) {
  const tp = useT().passport
  return (
    <Card className="!p-0 overflow-hidden">
      <details className="group border-b border-slate-100">
        <summary className="cursor-pointer list-none flex items-center gap-2 p-4 md:p-5 font-semibold text-deep"><FileText size={18} className="text-primary" /><span className="flex-1">{tp.method}</span><ChevronDown size={18} className="transition-transform group-open:rotate-180" /></summary>
        <div className="px-4 md:px-5 pb-5 text-sm text-slate-700 space-y-2">
          <ul className="list-disc pl-5 space-y-1.5">{tp.methodBody.map(s => <li key={s}>{s}</li>)}</ul>
          {p.methodology_version && <p className="text-xs text-muted">{tp.methodVersion(p.methodology_version)}</p>}
        </div>
      </details>
      <details className="group" open>
        <summary className="cursor-pointer list-none flex items-center gap-2 p-4 md:p-5 font-semibold text-deep"><Scale size={18} className="text-primary" /><span className="flex-1">{tp.legal}</span><ChevronDown size={18} className="transition-transform group-open:rotate-180" /></summary>
        <div className="px-4 md:px-5 pb-5 text-sm text-slate-700 space-y-3">
          <p className="leading-relaxed">{tp.legalBody}</p>
          {p.document?.sha256 && <div><p className="text-xs text-muted">{tp.hash}</p><p className="font-mono text-xs break-all bg-slate-50 rounded-lg p-2 ring-1 ring-slate-100 mt-1">{p.document.sha256}</p></div>}
        </div>
      </details>
    </Card>
  )
}

/* ---------- Composite view (HKD + bank) ---------- */
export function PassportView({ p, pdfPath, stressPath, monthly, extra, audience = 'owner', onRefresh, showCic = true }: { p: P; pdfPath: string; stressPath?: string; monthly?: Month[]; extra?: ReactNode; audience?: 'owner' | 'bank'; onRefresh?: () => void; showCic?: boolean }) {
  const tp = useT().passport
  const months = p.monthly?.length ? p.monthly : monthly ?? []
  return (
    <div className="space-y-4">
      <Hero p={p} />
      <Actions p={p} pdfPath={pdfPath} />
      {extra}
      {audience === 'bank' && (p.integrity || p.status) && <CreditSections p={p} audience="bank" />}
      {audience === 'bank' && showCic && p.cic && <CicBlock cic={p.cic} />}
      {audience === 'owner' && <CicCard cic={p.cic} onChange={onRefresh} />}
      {p.metrics && <MetricsGrid m={p.metrics} />}
      {p.evidence && <EvidenceSection ev={p.evidence} />}
      <div className="grid lg:grid-cols-2 gap-4 items-start">
        {(p.pillars?.length ?? 0) > 0 && <Pillars items={p.pillars!} />}
        {(p.reasons?.length ?? 0) > 0 && <Card><SectionTitle icon={<CalendarClock size={18} className="text-primary" />} title={tp.reasons} /><ul className="list-disc pl-5 text-sm space-y-1.5 text-slate-700">{p.reasons!.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>}
      </div>
      {months.length > 0 && <Monthly data={months} />}
      {stressPath && <Stress path={stressPath} />}
      {audience === 'owner' && <CreditSections p={p} audience="owner" />}
      {audience === 'owner' && p.evidence && !p.suggestions?.length && <Improve />}
      <Legal p={p} />
    </div>
  )
}

/* ---------- Stress test ---------- */
interface S { scenarios: { name: string; dscr: number; ok: boolean }[] }
const presets = [100e6, 200e6, 500e6]
export function Stress({ path }: { path: string }) {
  const t = useT(), ts = t.stress
  const { lang } = useI18n()
  const [f, setF] = useState({ loan_amount: 200000000, months: 24, rate_pct: 12 })
  const [res, setRes] = useState<S | null>(null); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr('')
    try { setRes(await api<S>(`${path}?lang=${lang}`, { body: f })) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  const numIn = (k: 'months' | 'rate_pct') => (e: { target: { value: string } }) => setF(p => ({ ...p, [k]: Number(e.target.value) }))
  return (
    <Card className="no-print">
      <SectionTitle title={ts.title} sub={ts.sub} />
      <form onSubmit={submit} className="grid sm:grid-cols-4 gap-3 items-end">
        <div>
          <label htmlFor="loan" className="text-xs font-medium text-slate-600">{ts.loan}</label>
          <input id="loan" className="input mt-1 tabular-nums" inputMode="numeric" value={f.loan_amount ? num(f.loan_amount) : ''} onChange={e => setF(p => ({ ...p, loan_amount: Number(e.target.value.replace(/\D/g, '')) || 0 }))} />
          <div className="flex gap-1 mt-1.5">{presets.map(v => <button type="button" key={v} aria-pressed={f.loan_amount === v} onClick={() => setF(p => ({ ...p, loan_amount: v }))} className={`text-xs px-2 py-0.5 rounded-full transition-colors ${f.loan_amount === v ? 'bg-primary text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}>{ts.preset(v / 1e6)}</button>)}</div>
        </div>
        <label className="text-xs font-medium text-slate-600 self-start">{ts.months}<input className="input mt-1" type="number" min={1} value={f.months} onChange={numIn('months')} /></label>
        <label className="text-xs font-medium text-slate-600 self-start">{ts.rate}<input className="input mt-1" type="number" step="0.1" min={0} value={f.rate_pct} onChange={numIn('rate_pct')} /></label>
        <Button className="self-start sm:mt-5" loading={busy} disabled={!f.loan_amount}>{busy ? ts.calcing : ts.calc}</Button>
      </form>
      {err && <p role="alert" className="text-sm text-red-600 mt-2">{err}</p>}
      <div aria-live="polite">{res && <div className="grid sm:grid-cols-3 gap-3 mt-4">{res.scenarios.map(s => (
        <div key={s.name} className={`fade-in rounded-2xl p-3 border ${s.ok ? 'bg-emerald-50 border-emerald-200' : 'bg-rose-50 border-rose-200'}`}>
          <p className="text-sm font-medium">{s.name}</p><p className="text-2xl font-semibold tabular-nums">DSCR {num2(s.dscr)}</p>
          <p className="text-xs text-slate-600">{ts.times(num1(s.dscr, 2))}</p>
          <p className={`text-xs font-semibold mt-1 ${s.ok ? 'text-emerald-700' : 'text-rose-700'}`}>{s.ok ? ts.pass : ts.fail}</p>
        </div>))}</div>}</div>
    </Card>
  )
}
