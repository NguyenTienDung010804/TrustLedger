import { useEffect, useState, type ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { AlertTriangle, ArrowRight, CheckCircle2, CircleSlash, Download, FileCheck2, Gauge as GaugeIcon, Lightbulb, ShieldAlert, ShieldCheck, ShieldQuestion, TrendingDown, TrendingUp, XCircle } from 'lucide-react'
import { Card, Grade, Badge, Button, useToast, type Tone } from './ui'
import { api, downloadFile, num, num1, short, vnd } from '../api'
import { useI18n, useT, type Lang } from '../i18n'

/* ---------- API types (all optional: backend v3 may lag) ---------- */
export interface Signal { id?: string; code?: string; severity?: string; value?: number | string | null; threshold?: number | string | null; text?: string; text_owner?: string; text_bank?: string; evidence_ids?: unknown[] }
export interface Check { id?: string; detail?: string; name?: string; status?: string; result?: string; severity?: string; value?: number | string | null; threshold?: number | string | null; text?: string; note?: string }
export interface Integrity { I?: number; index?: number; status?: string; signals?: Signal[]; checks?: Check[] }
export interface ReasonCode { code?: string; polarity?: string; points?: number; text?: string }
export interface Suggestion { id?: string; rule?: string; action?: string; priority?: number; effort?: number; est_points?: number; est_limit_delta?: number; title?: string; body?: string; progress?: string | { done?: number; total?: number; label?: string; current?: number; target?: number; text?: string } | null; link?: string }
export interface PdBand { grade?: string; band?: string; label?: string; calibrated?: boolean }
export interface CreditSummary {
  score?: number; grade?: string; financial_score?: number; suggested_limit?: number; status?: string; blocked_reasons?: string[]; status_reasons?: string[]; integrity_I?: number; integrity_status?: string; delta_vs_last_month?: { score?: number } | null
  evidence?: { score?: number }; evidence_score?: number; integrity?: Integrity; integrity_index?: number
  reason_codes?: ReasonCode[]; suggestions?: Suggestion[]; pd_band?: PdBand; prev_score?: number | null; score_delta?: number | null
  grade_label?: string; caps?: (string | { key?: string; text?: string })[]; simplified_appraisal?: boolean
  scope_statement?: string; assurance?: string | { scope?: string; limitations?: string[] }; limitations?: string[]
  model?: { model_version?: string; params_hash?: string }; model_version?: string; params_hash?: string; methodology_version?: string
  document?: { id?: string; superseded_by?: string | null }
}

export const sevTone = (s?: string): Tone => s === 'critical' || s === 'high' ? 'danger' : s === 'warn' ? 'warning' : s === 'info' ? 'primary' : 'neutral'
export const integrityOf = (p: CreditSummary) => {
  const ig = p.integrity
  const I = ig?.I ?? ig?.index ?? p.integrity_index ?? p.integrity_I
  const signals = ig?.signals ?? []
  const sev = (k: string) => signals.filter(s => s.severity === k).length
  let status = p.status === 'blocked' ? 'blocked' : (ig?.status ?? p.integrity_status)
  if (!status) status = sev('critical') ? 'blocked' : sev('high') >= 2 ? 'review' : sev('high') || sev('warn') ? 'flags' : I == null && !ig ? 'unknown' : 'clean'
  if (status === 'ok' || status === 'pass' || status === 'clear') status = 'clean'
  if (status === 'alert') status = 'review'
  return { I, signals, status, checks: ig?.checks ?? [] }
}
const statusTone: Record<string, Tone> = { clean: 'success', flags: 'warning', review: 'danger', blocked: 'danger', unknown: 'neutral' }

export function IntegrityChip({ p, dark }: { p: CreditSummary; dark?: boolean }) {
  const t = useT().cp, { status, I } = integrityOf(p)
  const label = t.igStatus[status as keyof typeof t.igStatus] ?? status
  const Icon = status === 'clean' ? ShieldCheck : status === 'unknown' ? ShieldQuestion : ShieldAlert
  const cls = dark
    ? `${status === 'clean' ? 'bg-emerald-500/90' : status === 'flags' ? 'bg-amber-500/90' : status === 'unknown' ? 'bg-white/20' : 'bg-rose-500/90'} text-white`
    : { success: 'bg-emerald-50 text-emerald-700', warning: 'bg-amber-50 text-amber-800', danger: 'bg-rose-50 text-rose-700', neutral: 'bg-slate-100 text-slate-700', primary: 'bg-blue-50 text-primary' }[statusTone[status] ?? 'neutral']
  return <span className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full ${cls}`}><Icon size={12} />{label}{I != null ? ` · I ${num1(I, 2)}` : ''}</span>
}

/* ---------- Load summary with fallbacks ---------- */
export function useCreditSummary() {
  const { lang } = useI18n()
  const [state, setState] = useState<{ data?: CreditSummary; error?: string; loading: boolean }>({ loading: true })
  useEffect(() => {
    const ac = new AbortController()
    let alive = true
    setState(s => ({ ...s, loading: true }))
    ;(async () => {
      let d: CreditSummary | undefined
      try { d = await api<CreditSummary>(`/passport/summary?lang=${lang}`, { signal: ac.signal }) }
      catch { try { d = await api<CreditSummary>(`/passport?lang=${lang}`, { signal: ac.signal }) } catch (e) { if (alive) setState({ loading: false, error: (e as Error).message }); return } }
      if (d && !d.suggestions?.length) {
        for (const path of [`/passport/suggestions?lang=${lang}`, `/me/passport/suggestions?lang=${lang}`]) {
          try { const s = await api<{ items?: Suggestion[] }>(path, { signal: ac.signal }); if (s?.items?.length) { d = { ...d, suggestions: s.items }; break } } catch { /* optional */ }
        }
      }
      if (alive) setState({ data: d, loading: false })
    })()
    return () => { alive = false; ac.abort() }
  }, [lang])
  return state
}

/* ---------- Dashboard hero ---------- */
export function CreditHero({ p }: { p: CreditSummary }) {
  const t = useT(), c = t.cp, toast = useToast()
  const [busy, setBusy] = useState<Lang | null>(null)
  const ev = p.evidence?.score ?? p.evidence_score
  const delta = p.score_delta ?? p.delta_vs_last_month?.score ?? (p.prev_score != null && p.score != null ? p.score - p.prev_score : null)
  const blocked = integrityOf(p).status === 'blocked'
  const building = p.grade === 'E'
  const neg = (p.reason_codes ?? []).filter(r => r.polarity !== 'positive' && r.polarity !== '+').slice(0, 3)
  const dl = async (l: Lang) => {
    setBusy(l)
    try { await downloadFile(`/passport/pdf?lang=${l}`, `TrustLedger-Passport-${p.document?.id ?? 'draft'}-${l}.pdf`); toast(t.passport.pdfOk) }
    catch (e) { toast((e as Error).message, false) } finally { setBusy(null) }
  }
  return (
    <div className="relative overflow-hidden rounded-3xl text-white bg-gradient-to-br from-deep via-primary to-accent shadow-xl fade-in">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_90%_0%,rgba(255,255,255,.18),transparent_45%)]" aria-hidden />
      <div className="relative p-5 md:p-6">
        <div className="flex items-start gap-4">
          <Grade g={p.grade} size="h-16 w-16 md:h-20 md:w-20 text-4xl md:text-5xl ring-4 ring-white/30 shadow-lg shrink-0" />
          <div className="min-w-0 flex-1">
            <p className="text-[11px] tracking-[.14em] font-semibold opacity-85">{c.eyebrow}</p>
            <p className="text-lg md:text-xl font-semibold mt-0.5">{blocked ? c.blocked : building ? c.building : p.grade_label ?? c.gradeLine(p.grade ?? '-')}</p>
            <div className="flex flex-wrap gap-1.5 mt-2">
              <IntegrityChip p={p} dark />
              {delta != null && delta !== 0 && <span className={`inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full ${delta > 0 ? 'bg-emerald-500/90' : 'bg-rose-500/90'}`}>{delta > 0 ? <TrendingUp size={12} /> : <TrendingDown size={12} />}{c.delta(delta > 0 ? `+${Math.round(delta)}` : `${Math.round(delta)}`)}</span>}
              {p.simplified_appraisal && <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-white/20"><FileCheck2 size={12} />{c.simplified}</span>}
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-5">
          <div className="rounded-2xl bg-white/12 ring-1 ring-white/15 p-3"><p className="text-[11px] opacity-80">{c.score}</p><p className="text-3xl font-bold tabular-nums leading-tight">{p.score == null ? '-' : Math.round(p.score)}<span className="text-sm font-medium opacity-70">/100</span></p></div>
          <div className="rounded-2xl bg-white/12 ring-1 ring-white/15 p-3"><p className="text-[11px] opacity-80">{c.evidence}</p><p className="text-3xl font-bold tabular-nums leading-tight">{ev == null ? '-' : Math.round(ev)}<span className="text-sm font-medium opacity-70">/100</span></p></div>
          <div className="col-span-2 rounded-2xl bg-white p-3 text-deep shadow-sm">
            <p className="text-[11px] text-slate-500 font-medium">{c.limit}</p>
            <p className="text-2xl md:text-3xl font-bold tabular-nums leading-tight"><span className="md:hidden">{short(p.suggested_limit)}</span><span className="hidden md:inline">{vnd(p.suggested_limit)}</span></p>
            {blocked && <p className="text-[11px] font-semibold text-rose-600">{c.limitBlocked}</p>}
          </div>
        </div>

        {blocked && (p.blocked_reasons ?? p.status_reasons ?? []).length > 0 && <ul className="mt-3 rounded-xl bg-rose-500/25 ring-1 ring-rose-200/40 p-3 text-xs space-y-1">{(p.blocked_reasons ?? p.status_reasons ?? []).map((r, i) => <li key={i} className="flex gap-1.5"><AlertTriangle size={14} className="shrink-0" />{c.ig[r as keyof typeof c.ig] ?? r}</li>)}</ul>}

        {neg.length > 0 && (
          <div className="mt-4">
            <p className="text-[11px] opacity-80 mb-1.5">{c.topReasons}</p>
            <ul className="flex flex-wrap gap-1.5">{neg.map((r, i) => <li key={i} className="text-xs rounded-full bg-white/15 ring-1 ring-white/20 px-2.5 py-1">{r.text ?? c.rc[r.code as keyof typeof c.rc] ?? r.code}{r.points ? <span className="opacity-75 tabular-nums"> · -{num1(r.points)}</span> : null}</li>)}</ul>
          </div>
        )}

        <div className="mt-5 flex flex-wrap gap-2">
          <Link to="/app/passport" className="btn bg-white text-deep hover:bg-blue-50 flex-1 sm:flex-none">{c.open}<ArrowRight size={16} /></Link>
          <Button onClick={() => dl('vi')} loading={busy === 'vi'} disabled={!!busy || blocked} className="!bg-white/15 !text-white ring-1 ring-white/30 flex-1 sm:flex-none" lang="vi"><Download size={16} />PDF VI</Button>
          <Button onClick={() => dl('en')} loading={busy === 'en'} disabled={!!busy || blocked} className="!bg-white/15 !text-white ring-1 ring-white/30 flex-1 sm:flex-none" lang="en"><Download size={16} />PDF EN</Button>
        </div>
      </div>
    </div>
  )
}

/* ---------- Suggestions ---------- */
const actionFor = (id?: string) => {
  switch (id) {
    case 'S01': case 'S02': case 'S03': case 'S04': case 'S05': case 'S10': return '/app/upload'
    case 'S06': case 'S12': case 'S14': return '/app/transactions'
    case 'S13': return '/app/forecast'
    case 'S08': return '/app/upload'
    default: return '/app/passport'
  }
}
const progressOf = (pr: Suggestion['progress']) => {
  if (!pr) return null
  if (typeof pr === 'string') { const m = /(\d+)\s*\/\s*(\d+)/.exec(pr); return { label: pr, ratio: m ? +m[1] / Math.max(1, +m[2]) : null } }
  const done = pr.done ?? pr.current, total = pr.total ?? pr.target
  const ratio = done != null && total ? done / total : null
  return { label: pr.label ?? pr.text ?? (done != null && total != null ? `${done}/${total}` : ''), ratio }
}
export function Suggestions({ items, compact }: { items?: Suggestion[]; compact?: boolean }) {
  const c = useT().cp
  const list = [...(items ?? [])].sort((a, b) => (a.priority ?? 99) - (b.priority ?? 99)).slice(0, 6)
  const total = list.reduce((a, s) => a + Math.max(0, s.est_points ?? 0), 0)
  return (
    <Card className="no-print bg-gradient-to-br from-blue-50/60 to-white">
      <div className="flex flex-wrap items-start justify-between gap-2 mb-3">
        <div><h2 className="text-base font-semibold text-deep flex items-center gap-2"><Lightbulb size={18} className="text-amber-500" />{c.sTitle}</h2><p className="text-xs text-muted mt-0.5">{c.sSub}</p></div>
        {total > 0 && <Badge tone="success">{c.sTotal(Math.round(total))}</Badge>}
      </div>
      {list.length === 0 ? <p className="text-sm text-muted flex items-center gap-2"><CheckCircle2 size={16} className="text-emerald-600" />{c.sNone}</p> : (
        <ol className={`grid gap-3 ${compact ? 'md:grid-cols-2' : 'md:grid-cols-2 xl:grid-cols-3'}`}>
          {list.map((s, i) => {
            const pr = progressOf(s.progress), effort = Math.max(1, Math.min(3, s.effort ?? 2))
            const title = s.title ?? c.sFallback[s.id as keyof typeof c.sFallback] ?? s.id
            return (
              <li key={s.id ?? i} className="rounded-2xl bg-white ring-1 ring-slate-200 p-4 flex flex-col gap-2 hover:ring-primary/40 transition">
                <div className="flex items-start gap-2">
                  <span className="grid place-items-center h-6 w-6 rounded-full bg-primary text-white text-xs font-bold shrink-0">{i + 1}</span>
                  <p className="font-semibold text-sm text-slate-900 flex-1 min-w-0">{title}</p>
                  {s.est_points != null && s.est_points > 0 && <span className="shrink-0 rounded-full bg-emerald-50 text-emerald-700 text-xs font-bold px-2 py-0.5 tabular-nums">{c.pts(Math.round(s.est_points))}</span>}
                </div>
                {s.body && <p className="text-xs text-slate-600 leading-relaxed">{s.body}</p>}
                {pr && <div>{pr.ratio != null && <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden"><div className="h-full bg-gradient-to-r from-accent to-primary bar-grow" style={{ width: `${Math.min(100, pr.ratio * 100)}%` }} /></div>}<p className="text-[11px] text-muted mt-1 tabular-nums">{c.progress}: {pr.label}</p></div>}
                <div className="mt-auto flex items-center justify-between gap-2 pt-1">
                  <span className="flex items-center gap-1 text-[11px] text-muted" aria-label={c.effortL(effort)} title={c.effortL(effort)}>{c.effort}{[1, 2, 3].map(k => <span key={k} className={`h-1.5 w-1.5 rounded-full ${k <= effort ? 'bg-amber-500' : 'bg-slate-200'}`} />)}{s.est_limit_delta ? <span className="ml-2 tabular-nums">{c.limitDelta(short(s.est_limit_delta))}</span> : null}</span>
                  <Link to={s.link ?? actionFor(s.id)} className="text-xs font-semibold text-primary inline-flex items-center gap-1 hover:underline">{c.doIt}<ArrowRight size={13} /></Link>
                </div>
              </li>
            )
          })}
        </ol>
      )}
      <p className="text-[11px] text-muted mt-3">{c.sNote}</p>
    </Card>
  )
}

/* ---------- Reason codes + PD band ---------- */
export function ReasonCodes({ p }: { p: CreditSummary }) {
  const c = useT().cp
  const rc = p.reason_codes ?? []
  if (!rc.length && !p.pd_band) return null
  const pos = rc.filter(r => r.polarity === 'positive' || r.polarity === '+'), neg = rc.filter(r => !pos.includes(r))
  const row = (r: ReasonCode, i: number, good: boolean) => <li key={i} className="flex items-start gap-2 text-sm"><span className={`mt-0.5 ${good ? 'text-emerald-600' : 'text-rose-600'}`}>{good ? <TrendingUp size={15} /> : <TrendingDown size={15} />}</span><span className="flex-1">{r.text ?? c.rc[r.code as keyof typeof c.rc] ?? r.code}{r.code && <span className="text-[11px] text-muted ml-1.5 font-mono">{r.code}</span>}</span>{r.points != null && <span className="text-xs tabular-nums text-muted">{good ? '+' : '-'}{num1(Math.abs(r.points))}</span>}</li>
  return (
    <Card>
      <h2 className="text-base font-semibold text-deep flex items-center gap-2 mb-3"><GaugeIcon size={18} className="text-primary" />{c.rcTitle}</h2>
      <div className="grid md:grid-cols-2 gap-4">
        <div><p className="label mb-1.5">{c.rcNeg}</p><ul className="space-y-1.5">{neg.length ? neg.map((r, i) => row(r, i, false)) : <li className="text-sm text-muted">-</li>}</ul></div>
        <div><p className="label mb-1.5">{c.rcPos}</p><ul className="space-y-1.5">{pos.length ? pos.map((r, i) => row(r, i, true)) : <li className="text-sm text-muted">-</li>}</ul></div>
      </div>
      {p.pd_band && (
        <div className="mt-4 rounded-xl bg-amber-50 ring-1 ring-amber-200 p-3">
          <p className="text-sm"><span className="font-semibold">{c.pdTitle}:</span> <span className="tabular-nums">{p.pd_band.band ?? '-'}</span>{p.pd_band.grade ? ` (${p.pd_band.grade})` : ''}</p>
          <p className="text-xs text-amber-900 mt-1">{p.pd_band.label ?? c.pdLabel}</p>
          {p.pd_band.calibrated === false && <Badge tone="warning" className="mt-1.5">{c.uncalibrated}</Badge>}
        </div>
      )}
    </Card>
  )
}

/* ---------- Integrity checks ---------- */
const chkState = (k: Check) => {
  const s = (k.status ?? k.result ?? '').toLowerCase()
  if (s.startsWith('n/a') || s === 'na' || s === 'not_run') return 'na'
  if (s === 'pass' || s === 'ok') return 'pass'
  return s ? 'fail' : 'na'
}
export function IntegrityPanel({ p, audience = 'owner' }: { p: CreditSummary; audience?: 'owner' | 'bank' }) {
  const c = useT().cp
  const { status, signals, checks, I } = integrityOf(p)
  if (status === 'unknown' && !checks.length) return null
  const banner: Record<string, string> = { clean: 'bg-emerald-50 border-emerald-200 text-emerald-800', flags: 'bg-amber-50 border-amber-200 text-amber-900', review: 'bg-rose-50 border-rose-200 text-rose-800', blocked: 'bg-rose-50 border-rose-300 text-rose-900' }
  const counts = { pass: 0, fail: 0, na: 0 }
  checks.forEach(k => { counts[chkState(k)]++ })
  return (
    <Card>
      <h2 className="text-base font-semibold text-deep flex items-center gap-2 mb-3"><ShieldCheck size={18} className="text-primary" />{c.igTitle}</h2>
      <div role={status === 'clean' ? undefined : 'alert'} className={`rounded-xl border p-3 text-sm flex gap-2 ${banner[status] ?? 'bg-slate-50 border-slate-200'}`}>
        {status === 'clean' ? <ShieldCheck size={18} className="shrink-0" /> : <ShieldAlert size={18} className="shrink-0" />}
        <div><p className="font-semibold">{c.igStatus[status as keyof typeof c.igStatus] ?? status}{I != null ? ` · ${c.igIndex} ${num1(I, 2)}` : ''}</p><p className="text-xs mt-0.5">{c.igBanner[status as keyof typeof c.igBanner] ?? ''}</p></div>
      </div>
      {signals.length > 0 && (
        <ul className="mt-3 space-y-2">{signals.map((s, i) => (
          <li key={i} className="rounded-xl ring-1 ring-slate-200 p-3 flex gap-2 items-start">
            <Badge tone={sevTone(s.severity)}>{c.sev[s.severity as keyof typeof c.sev] ?? s.severity ?? '-'}</Badge>
            <div className="min-w-0 flex-1"><p className="text-sm font-medium">{(audience === 'bank' ? s.text_bank : s.text_owner) ?? s.text ?? c.ig[(s.id ?? s.code) as keyof typeof c.ig] ?? s.id}</p>
              <p className="text-[11px] text-muted font-mono">{s.id ?? s.code}{s.value != null ? ` · ${c.value} ${typeof s.value === 'number' ? num1(s.value, 2) : s.value}` : ''}{s.threshold != null ? ` · ${c.threshold} ${typeof s.threshold === 'number' ? num1(s.threshold, 2) : s.threshold}` : ''}</p></div>
          </li>))}</ul>
      )}
      {checks.length > 0 && (
        <details className="group mt-3 rounded-xl bg-slate-50 ring-1 ring-slate-100" open={audience === 'bank'}>
          <summary className="cursor-pointer list-none p-3 text-sm font-medium flex flex-wrap gap-2 items-center">{c.checksRun(checks.length)}<Badge tone="success">{c.pass} {counts.pass}</Badge><Badge tone="danger">{c.fail} {counts.fail}</Badge><Badge>{c.na} {counts.na}</Badge></summary>
          <ul className="px-3 pb-3 divide-y divide-slate-200">{checks.map((k, i) => {
            const st = chkState(k)
            return <li key={i} className="py-2 flex items-start gap-2 text-xs">
              {st === 'pass' ? <CheckCircle2 size={15} className="text-emerald-600 shrink-0" /> : st === 'fail' ? <XCircle size={15} className="text-rose-600 shrink-0" /> : <CircleSlash size={15} className="text-slate-400 shrink-0" />}
              <span className="flex-1 min-w-0"><span className="font-mono text-slate-500 mr-1.5">{k.id}</span>{k.name ?? k.text ?? c.ig[k.id as keyof typeof c.ig] ?? ''}{st === 'na' && <span className="text-muted"> · {k.note ?? k.detail ?? c.notCaptured}</span>}</span>
              {st === 'fail' && k.severity && <Badge tone={sevTone(k.severity)}>{c.sev[k.severity as keyof typeof c.sev] ?? k.severity}</Badge>}
              {k.value != null && <span className="tabular-nums text-slate-600">{typeof k.value === 'number' ? num1(k.value, 2) : k.value}{k.threshold != null ? ` / ${typeof k.threshold === 'number' ? num1(k.threshold, 2) : k.threshold}` : ''}</span>}
            </li>
          })}</ul>
        </details>
      )}
    </Card>
  )
}

/* ---------- Assurance, scope, limitations ---------- */
export function AssurancePanel({ p }: { p: CreditSummary }) {
  const c = useT().cp
  const mv = p.model?.model_version ?? p.model_version ?? p.methodology_version, ph = p.model?.params_hash ?? p.params_hash
  const as = typeof p.assurance === 'object' && p.assurance ? p.assurance : undefined
  const lim = p.limitations?.length ? p.limitations : as?.limitations?.length ? as.limitations : c.limitations
  return (
    <Card>
      <h2 className="text-base font-semibold text-deep flex items-center gap-2 mb-2"><FileCheck2 size={18} className="text-primary" />{c.asTitle}</h2>
      <p className="text-sm text-slate-700 leading-relaxed">{p.scope_statement ?? (typeof p.assurance === 'string' ? p.assurance : as?.scope) ?? c.asBody}</p>
      <h3 className="text-sm font-semibold mt-4 mb-1.5">{c.limTitle}</h3>
      <ul className="list-disc pl-5 text-sm space-y-1 text-slate-700">{lim.map((l, i) => <li key={i}>{l}</li>)}</ul>
      {(mv || ph) && <dl className="mt-4 grid sm:grid-cols-2 gap-2 text-xs">
        {mv && <div><dt className="text-muted">{c.modelVersion}</dt><dd className="font-mono font-semibold">{mv}</dd></div>}
        {ph && <div><dt className="text-muted">{c.paramsHash}</dt><dd className="font-mono break-all">{ph}</dd></div>}
      </dl>}
      <p className="text-[11px] text-muted mt-3">{c.governance}</p>
    </Card>
  )
}

/* ---------- Owner representation (ISA 580 style) and debt self-declaration ---------- */
export function RepresentationCard() {
  const { lang } = useI18n(), toast = useToast()
  const vi = lang === 'vi'
  const [rep, setRep] = useState<{ version?: string; title?: string; items?: string[]; accepted?: boolean } | null>(null)
  const [debts, setDebts] = useState<unknown[] | null>(null)
  const [busy, setBusy] = useState(false)
  const load = () => { api(`/representation?lang=${lang}`).then(setRep).catch(() => setRep(null)); api<unknown[]>('/debts').then(setDebts).catch(() => setDebts(null)) }
  useEffect(load, [lang])
  if (!rep || (rep.accepted && debts && debts.length)) return null
  const run = async (fn: () => Promise<unknown>) => { setBusy(true); try { await fn(); toast(vi ? 'Đã lưu. Tải lại trang để cập nhật hộ chiếu.' : 'Saved. Reload to refresh the passport.'); load() } catch (e) { toast((e as Error).message, false) } finally { setBusy(false) } }
  return (
    <Card className="border border-amber-200 bg-amber-50/60">
      <h2 className="text-base font-semibold text-deep flex items-center gap-2 mb-2"><FileCheck2 size={18} className="text-amber-600" />{vi ? 'Cần bạn xác nhận trước khi chia sẻ' : 'Your confirmation is needed before sharing'}</h2>
      {!rep.accepted && <>
        <p className="text-sm font-medium">{rep.title}</p>
        <ul className="list-disc pl-5 text-sm space-y-1 text-slate-700 my-2">{(rep.items ?? []).map((x, i) => <li key={i}>{x}</li>)}</ul>
        <Button disabled={busy} onClick={() => run(() => api('/representation', { method: 'POST', body: { version: rep.version, accept_all: true } }))}>{vi ? 'Tôi xác nhận toàn bộ cam kết' : 'I confirm all statements'}</Button>
      </>}
      {debts && !debts.length && <div className="mt-3 text-sm">
        <p className="text-slate-700 mb-2">{vi ? 'Khai báo khoản vay hiện có (ngân hàng sẽ đối chiếu CIC).' : 'Declare existing loans (the bank will check CIC).'}</p>
        <Button disabled={busy} onClick={() => run(() => api('/debts', { method: 'POST', body: { none: true } }))}>{vi ? 'Tôi không có khoản vay nào' : 'I have no loans'}</Button>
      </div>}
    </Card>
  )
}

export function CreditSections({ p, audience = 'owner', extra }: { p: CreditSummary; audience?: 'owner' | 'bank'; extra?: ReactNode }) {
  return (
    <div className="space-y-4">
      {audience === 'owner' && <RepresentationCard />}
      <IntegrityPanel p={p} audience={audience} />
      <ReasonCodes p={p} />
      {audience === 'owner' && <Suggestions items={p.suggestions} />}
      {extra}
      <AssurancePanel p={p} />
    </div>
  )
}

export const fmtNum = num
