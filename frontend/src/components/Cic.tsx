import { useEffect, useState } from 'react'
import { BadgeCheck, FileUp, Landmark, Lock, Trash2 } from 'lucide-react'
import { Card, Badge, Button, useToast, invalidate, type Tone } from './ui'
import { api, fdate, vnd } from '../api'
import { useT } from '../i18n'

export type CicStatus = 'none' | 'pending' | 'verified' | 'self_reported' | 'stale'
export interface CicInfo {
  status?: CicStatus; report_date?: string | null; debt_group?: number | null; cic_score?: number | null
  total_outstanding?: number | null; monthly_debt_service?: number | null; lenders_count?: number | null
  bonus_points?: number | null; badge?: boolean; note?: string | null
}
interface CicRecord { id?: number | string; source?: string; report_date?: string; debt_group?: number; verified?: boolean; parsed_ok?: boolean; status?: string; kind?: string; cic_score?: number | null; total_outstanding?: number; monthly_debt_service?: number; lenders_count?: number; has_bad_debt_5y?: boolean; card_overdue?: boolean; request_status?: string | null }
interface CicList { reports?: CicRecord[]; requests?: CicRecord[]; consent_version?: string; consent_text?: string }

const statusTone: Record<CicStatus, Tone> = { none: 'neutral', pending: 'primary', verified: 'success', self_reported: 'warning', stale: 'warning' }
const groupTone = (g?: number | null): Tone => g == null ? 'neutral' : g <= 1 ? 'success' : g === 2 ? 'warning' : 'danger'

/** Small "CIC-backed" pill, for dark hero backgrounds */
export const CicBadge = ({ cic }: { cic?: CicInfo | null }) => {
  const t = useT().cic
  if (!cic?.badge) return null
  return <span className="inline-flex items-center gap-1 text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-500/90"><BadgeCheck size={12} />{t.badge}</span>
}

function Figures({ cic }: { cic: CicInfo }) {
  const t = useT().cic
  const rows: [string, string][] = []
  if (cic.report_date) rows.push([t.reportDate, fdate(cic.report_date)])
  if (cic.debt_group != null) rows.push([t.debtGroup, t.group(cic.debt_group)])
  if (cic.cic_score != null) rows.push([t.cicScore, String(cic.cic_score)])
  if (cic.total_outstanding != null) rows.push([t.outstanding, vnd(cic.total_outstanding)])
  if (cic.monthly_debt_service != null) rows.push([t.debtService, vnd(cic.monthly_debt_service)])
  if (cic.lenders_count != null) rows.push([t.lenders, String(cic.lenders_count)])
  if (cic.bonus_points) rows.push([t.bonus, `+${cic.bonus_points}`])
  if (!rows.length) return null
  return <dl className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-sm mt-3">{rows.map(([k, v]) => <div key={k} className="rounded-xl bg-slate-50 p-2"><dt className="text-[11px] text-muted">{k}</dt><dd className="font-semibold tabular-nums">{v}</dd></div>)}</dl>
}

function Head({ cic }: { cic: CicInfo }) {
  const t = useT().cic
  const st = cic.status ?? 'none'
  return (
    <div className="flex flex-wrap items-center gap-2">
      <h2 className="text-base font-semibold text-deep flex items-center gap-2"><Landmark size={18} className="text-primary" />{t.title}</h2>
      <Badge tone={statusTone[st] ?? 'neutral'}>{t.status[st] ?? st}</Badge>
      {cic.debt_group != null && <Badge tone={groupTone(cic.debt_group)}>{t.group(cic.debt_group)}</Badge>}
      {cic.badge && <Badge tone="success">{t.badge}</Badge>}
    </div>
  )
}

/** Read-only block for the bank view */
export function CicBlock({ cic }: { cic?: CicInfo | null }) {
  const t = useT().cic
  if (!cic) return null
  return (
    <Card>
      <Head cic={cic} />
      {(cic.status ?? 'none') === 'none' ? <p className="text-sm text-muted mt-2">{t.bankNone}</p> : <Figures cic={cic} />}
      {cic.note && <p className="text-xs text-muted mt-2">{cic.note}</p>}
      <p className="text-[11px] text-muted mt-2">{cic.status === 'verified' ? t.bankVerifiedNote : t.bankSelfNote}</p>
    </Card>
  )
}

const emptyForm = { report_date: '', debt_group: 1, cic_score: '', total_outstanding: '', monthly_debt_service: '', lenders_count: '', has_bad_debt_5y: false, card_overdue: false }

/** Owner card: status, figures, upload, manual form, assisted request */
export function CicCard({ cic, onChange }: { cic?: CicInfo | null; onChange?: () => void }) {
  const t = useT().cic, toast = useToast()
  const [list, setList] = useState<CicList | null>(null)
  const [busy, setBusy] = useState(false)
  const [mode, setMode] = useState<'none' | 'manual'>('none')
  const [form, setForm] = useState(emptyForm)
  const [consent, setConsent] = useState(false)
  const [draftId, setDraftId] = useState<number | string | null>(null)
  const [dateErr, setDateErr] = useState(false)
  const load = () => { api<CicList | CicRecord[]>('/cic').then(d => setList(Array.isArray(d) ? { reports: d } : d)).catch(() => setList(null)) }
  useEffect(load, [])
  const done = (msg: string) => { toast(msg); invalidate('/passport'); load(); onChange?.() }
  const run = async (fn: () => Promise<unknown>, msg: string) => { setBusy(true); try { await fn(); done(msg) } catch (e) { toast((e as Error).message, false) } finally { setBusy(false) } }

  const upload = (file?: File) => {
    if (!file) return
    const fd = new FormData(); fd.append('file', file)
    run(async () => {
      const r = await api<{ parsed_ok?: boolean; report?: CicRecord } & CicRecord>('/cic/upload', { form: fd })
      const rec = r.report ?? r
      if (rec.parsed_ok === false) {
        setDraftId(rec.id ?? null); setForm({ ...emptyForm, report_date: rec.report_date ?? '' }); setMode('manual'); toast(t.parseFailed, false)
      }
    }, t.uploaded)
  }
  const n = (v: string) => v === '' ? null : Number(v.replace(/\D/g, '')) || 0
  const submitManual = () => {
    if (!form.report_date) { setDateErr(true); document.getElementById('cic-report-date')?.focus(); return }
    return run(() => api('/cic/manual', { body: {
    ...(draftId != null ? { report_id: draftId } : {}),
    report_date: form.report_date || null, debt_group: form.debt_group, cic_score: n(form.cic_score), total_outstanding: n(form.total_outstanding) ?? 0,
    monthly_debt_service: n(form.monthly_debt_service) ?? 0, lenders_count: n(form.lenders_count) ?? 0, has_bad_debt_5y: form.has_bad_debt_5y, card_overdue: form.card_overdue,
  } }).then(() => { setMode('none'); setDraftId(null) }), t.saved)
  }
  const request = () => run(() => api('/cic/request', { body: { consent: true, consent_version: list?.consent_version ?? 'CIC-CONSENT-1.0' } }), t.requested)
  const del = (id: number | string) => run(() => api(`/cic/${id}`, { method: 'DELETE' }), t.deleted)

  const c: CicInfo = cic ?? { status: 'none' }
  const reports = list?.reports ?? []
  const pendingReq = (list?.requests ?? []).find(r => (r.request_status ?? r.status) === 'pending' || (r.request_status ?? r.status) === 'processing')
  const txt = (k: keyof typeof emptyForm, label: string, numeric = true) => {
    const isDate = k === 'report_date', err = isDate && dateErr
    return (
      <label className="text-xs font-medium text-slate-600">{label}{isDate && <span className="text-rose-600" aria-hidden> *</span>}
        <input id={isDate ? 'cic-report-date' : undefined} className="input mt-1 tabular-nums" inputMode={numeric ? 'numeric' : undefined} type={isDate ? 'date' : 'text'} required={isDate}
          aria-invalid={err || undefined} aria-describedby={err ? 'cic-report-date-err' : undefined} value={String(form[k])}
          onChange={e => { if (isDate && e.target.value) setDateErr(false); setForm(f => ({ ...f, [k]: e.target.value })) }} />
        {err && <span id="cic-report-date-err" role="alert" className="block mt-1 text-xs font-normal text-rose-700">{t.dateRequired}</span>}
      </label>
    )
  }
  return (
    <Card>
      <Head cic={c} />
      <p className="text-sm text-slate-700 mt-2">{c.note ?? t.intro[c.status ?? 'none'] ?? t.intro.none}</p>
      <Figures cic={c} />

      {reports.length > 0 && <ul className="mt-3 divide-y divide-slate-100 text-sm">{reports.map(r => (
        <li key={r.id} className="flex items-center gap-2 py-2">
          <span className="flex-1 min-w-0">{t.source[(r.source ?? 'manual') as keyof typeof t.source] ?? r.source} · {fdate(r.report_date)}{r.debt_group != null ? ` · ${t.group(r.debt_group)}` : ''}</span>
          <Badge tone={r.verified ? 'success' : 'warning'}>{r.verified ? t.tierA : t.tierB}</Badge>
          {r.id != null && <button className="p-1.5 text-slate-500 hover:text-rose-600" aria-label={t.delete} disabled={busy} onClick={() => del(r.id!)}><Trash2 size={16} /></button>}
        </li>))}</ul>}

      <div className="flex flex-wrap gap-2 mt-4">
        <label className={`btn btn-primary inline-flex items-center gap-1.5 cursor-pointer ${busy ? 'opacity-60 pointer-events-none' : ''}`}>
          <FileUp size={16} />{t.upload}
          <input type="file" accept="application/pdf,.pdf" className="sr-only" onChange={e => { upload(e.target.files?.[0]); e.target.value = '' }} />
        </label>
        <Button variant="ghost" disabled={busy} onClick={() => setMode(m => m === 'manual' ? 'none' : 'manual')}>{t.manual}</Button>
      </div>
      <p className="text-xs text-muted mt-2">{t.howTo}</p>

      {mode === 'manual' && <div className="mt-4 rounded-xl border border-slate-200 p-3">
        <p className="text-xs text-muted mb-2">{t.manualHint}</p>
        <div className="grid sm:grid-cols-3 gap-3">
          {txt('report_date', t.reportDate, false)}
          <label className="text-xs font-medium text-slate-600">{t.debtGroup}
            <select className="input mt-1" value={form.debt_group} onChange={e => setForm(f => ({ ...f, debt_group: Number(e.target.value) }))}>{[1, 2, 3, 4, 5].map(g => <option key={g} value={g}>{t.group(g)}</option>)}</select>
          </label>
          {txt('cic_score', t.cicScore)}
          {txt('total_outstanding', t.outstanding)}
          {txt('monthly_debt_service', t.debtService)}
          {txt('lenders_count', t.lenders)}
        </div>
        <div className="flex flex-wrap gap-4 mt-3 text-sm">
          <label className="inline-flex items-center gap-2"><input type="checkbox" checked={form.has_bad_debt_5y} onChange={e => setForm(f => ({ ...f, has_bad_debt_5y: e.target.checked }))} />{t.badDebt}</label>
          <label className="inline-flex items-center gap-2"><input type="checkbox" checked={form.card_overdue} onChange={e => setForm(f => ({ ...f, card_overdue: e.target.checked }))} />{t.cardOverdue}</label>
        </div>
        <Button className="mt-3" disabled={busy} onClick={submitManual}>{t.saveManual}</Button>
      </div>}

      <div className="mt-4 rounded-xl bg-slate-50 p-3">
        <p className="text-sm font-semibold">{t.assistedTitle}</p>
        <p className="text-xs text-slate-600 mt-1">{t.assistedBody}</p>
        {pendingReq
          ? <p className="mt-2"><Badge tone="primary">{t.reqStatus[(pendingReq.request_status ?? pendingReq.status ?? 'pending') as keyof typeof t.reqStatus] ?? pendingReq.request_status}</Badge></p>
          : <>
            <label className="flex items-start gap-2 text-xs text-slate-700 mt-2"><input type="checkbox" className="mt-0.5" checked={consent} onChange={e => setConsent(e.target.checked)} /><span>{t.consentText}</span></label>
            <Button className="mt-2" variant="ghost" disabled={busy || !consent} onClick={request}>{t.assisted}</Button>
          </>}
      </div>
      <p className="text-[11px] text-muted mt-3 flex items-center gap-1.5"><Lock size={12} />{t.privacy}</p>
    </Card>
  )
}
