import { useEffect, useRef, useState, type DragEvent, type ReactNode } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { AlertTriangle, BadgeCheck, CheckCircle2, Clock, Copy, FileUp, Info, Lock, ShieldCheck, ShieldX, XCircle } from 'lucide-react'
import Logo from '../components/Logo'
import { Grade, Skeleton, Spinner, useFetch, useToast } from '../components/ui'
import { api, fdate, fdatetime, num, vnd } from '../api'
import { LangSwitch, useT } from '../i18n'

type Status = 'valid' | 'expired' | 'revoked' | 'superseded' | 'invalid' | 'not_found'
interface V {
  id: string; status: Status | 'unknown' | 'unknown_copy'; business_name?: string; grade?: string; score?: number; limit_vnd?: number
  issued_at?: string; valid_until?: string; recipient?: string; issued_to?: string | null; copy_no?: number | null; pdf_sha256?: string
  methodology_version?: string; supersedes?: string | null; superseded_by?: string | null
  // legacy fields
  valid?: boolean; revoked?: boolean; sha256?: string; business_name_masked?: string
}

const tone: Record<Status, { box: string; text: string; sub: string; Icon: typeof ShieldCheck }> = {
  valid: { box: 'bg-emerald-50 ring-emerald-200', text: 'text-emerald-900', sub: 'text-emerald-800', Icon: ShieldCheck },
  expired: { box: 'bg-amber-50 ring-amber-200', text: 'text-amber-900', sub: 'text-amber-800', Icon: Clock },
  superseded: { box: 'bg-amber-50 ring-amber-200', text: 'text-amber-900', sub: 'text-amber-800', Icon: AlertTriangle },
  invalid: { box: 'bg-rose-50 ring-rose-200', text: 'text-rose-900', sub: 'text-rose-800', Icon: ShieldX },
  revoked: { box: 'bg-rose-50 ring-rose-200', text: 'text-rose-900', sub: 'text-rose-800', Icon: ShieldX },
  not_found: { box: 'bg-slate-50 ring-slate-200', text: 'text-slate-900', sub: 'text-slate-700', Icon: XCircle },
}

async function sha256Hex(buf: ArrayBuffer) {
  const h = await crypto.subtle.digest('SHA-256', buf)
  return [...new Uint8Array(h)].map(b => b.toString(16).padStart(2, '0')).join('')
}

// Server status is authoritative; "valid" is shown only when both status and the valid flag agree.
function normStatus(d?: V | null): Status {
  if (!d || d.status === 'unknown') return 'not_found'
  if (d.status === 'unknown_copy' || d.status === 'invalid') return 'invalid'
  if (d.status) return d.status === 'valid' && d.valid === false ? 'invalid' : d.status
  return d.revoked ? 'revoked' : d.valid ? 'valid' : 'expired'
}

export default function Verify() {
  const { id = '' } = useParams()
  const t = useT(), tv = t.verify, toast = useToast()
  const [sp] = useSearchParams()
  const copyNo = sp.get('copy')
  const f = useFetch<V>(`/verify/${encodeURIComponent(id)}${copyNo && /^\d+$/.test(copyNo) ? `?copy=${copyNo}` : ''}`)
  useEffect(() => { document.title = `${tv.title} · TrustLedger` }, [tv.title])
  const d = f.data
  const status: Status = normStatus(f.error?.status === 404 ? undefined : d)
  const hash = d?.pdf_sha256 ?? d?.sha256 ?? ''
  const copy = async () => { try { await navigator.clipboard.writeText(hash); toast(t.common.copied) } catch { toast(t.common.copyFail, false) } }
  const s = tone[status] ?? tone.not_found
  const showBanner = !!d || !!f.error

  const facts: [string, ReactNode, boolean?][] = d ? [
    [tv.id, <span className="font-mono break-all">{d.id}</span>],
    [tv.business, d.business_name ?? d.business_name_masked ?? '-'],
    [tv.grade, d.grade ? <span className="inline-flex items-center gap-2"><Grade g={d.grade} size="h-8 w-8 text-base" />{d.score != null && <span className="tabular-nums text-slate-600">{tv.score} {num(d.score)}</span>}</span> : '-'],
    [tv.limit, d.limit_vnd != null ? <span className="tabular-nums">{vnd(d.limit_vnd)}</span> : '-'],
    [tv.recipient, d.issued_to || d.recipient || '-'],
    [tv.copyNo, d.copy_no != null ? <span className="tabular-nums">{d.copy_no}</span> : '-'],
    [tv.issued, <span className="tabular-nums">{fdatetime(d.issued_at) || '-'}</span>],
    [tv.until, <span className="tabular-nums">{fdate(d.valid_until) || '-'}</span>],
    [tv.method, d.methodology_version || '-'],
    ...(d.supersedes ? [[tv.supersedes, <Link className="font-mono text-primary underline break-all" to={`/verify/${encodeURIComponent(d.supersedes)}`}>{d.supersedes}</Link>]] as [string, ReactNode][] : []),
    ...(d.superseded_by ? [[tv.supersededBy, <Link className="font-mono text-primary underline break-all" to={`/verify/${encodeURIComponent(d.superseded_by)}`}>{d.superseded_by}</Link>]] as [string, ReactNode][] : []),
  ] : []

  return (
    <div className="min-h-[100dvh] bg-transparent">
      <header className="max-w-3xl mx-auto flex items-center justify-between px-4 py-4">
        <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
        <LangSwitch />
      </header>
      <main id="main" className="max-w-3xl mx-auto px-4 pb-16 space-y-5">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-primary flex items-center gap-1.5"><Lock size={13} />TrustLedger Verify</p>
          <h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep mt-1">{tv.title}</h1>
          <p className="text-sm text-muted mt-1">{tv.sub}</p>
        </div>

        <section className="card rounded-3xl overflow-hidden shadow-sm" aria-live="polite" aria-busy={f.loading && !d}>
          {!showBanner && <div className="p-6 space-y-3"><Skeleton className="h-20" /><Skeleton className="h-40" /><span className="sr-only">{tv.checking}</span></div>}
          {showBanner && (
            <div className={`p-5 md:p-7 flex items-start gap-4 ring-1 ring-inset ${s.box} fade-in`}>
              <s.Icon size={44} className={`shrink-0 ${s.text}`} aria-hidden />
              <div className="min-w-0">
                <p role="status" className={`text-2xl md:text-3xl font-bold ${s.text}`}>{tv.status[status]}</p>
                <p className={`text-sm md:text-base mt-1 ${s.sub}`}>{f.error && f.error.status !== 404 ? f.error.message : tv.statusSub[status]}</p>
                {status === 'not_found' && <p className="font-mono text-xs mt-2 break-all text-slate-500">{id}</p>}
                {status === 'superseded' && d?.superseded_by && <Link to={`/verify/${encodeURIComponent(d.superseded_by)}`} className="btn btn-ghost mt-3">{tv.openNew}</Link>}
              </div>
            </div>
          )}
          {d && status !== 'not_found' && (
            <div className="p-5 md:p-7">
              <h2 className="text-sm font-semibold text-deep mb-2">{tv.facts}</h2>
              <dl className="divide-y divide-slate-100 text-sm">
                {facts.map(([k, v]) => (
                  <div key={k} className="grid grid-cols-[minmax(0,40%)_1fr] gap-3 py-2.5">
                    <dt className="text-muted">{k}</dt><dd className="font-medium text-slate-900 min-w-0">{v}</dd>
                  </div>
                ))}
              </dl>
              {hash && <div className="mt-4">
                <div className="flex items-center justify-between gap-2"><p className="label">{tv.hash}</p>
                  <button onClick={copy} className="inline-flex items-center gap-1 min-h-9 px-2 rounded-lg text-primary text-[13px] font-medium hover:bg-primary-soft"><Copy size={14} />{tv.copyHash}</button></div>
                <p className="font-mono text-[12px] break-all bg-surface-2 rounded-lg p-3 mt-1">{hash}</p>
                <p className="text-xs text-muted mt-2">{tv.compare}</p>
              </div>}
            </div>
          )}
        </section>

        {d && status !== 'not_found' && <FileCheck id={d.id} expected={hash} />}

        <section className="grid md:grid-cols-2 gap-4">
          <div className="card p-5">
            <h2 className="font-semibold text-deep flex items-center gap-2"><CheckCircle2 size={18} className="text-emerald-600" />{tv.proves}</h2>
            <ul className="mt-2 space-y-1.5 text-sm text-slate-700 list-disc pl-5">{tv.provesList.map(x => <li key={x}>{x}</li>)}</ul>
          </div>
          <div className="card p-5">
            <h2 className="font-semibold text-deep flex items-center gap-2"><Info size={18} className="text-amber-600" />{tv.notProves}</h2>
            <ul className="mt-2 space-y-1.5 text-sm text-slate-700 list-disc pl-5">{tv.notProvesList.map(x => <li key={x}>{x}</li>)}</ul>
            <p className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-600">{tv.planned}</p>
          </div>
        </section>

        <p className="text-xs text-muted flex items-center gap-1.5"><BadgeCheck size={14} />{tv.privacy}</p>
        <Link to="/" className="btn btn-ghost">{tv.back}</Link>
      </main>
    </div>
  )
}

function FileCheck({ id, expected }: { id: string; expected: string }) {
  const tv = useT().verify
  const input = useRef<HTMLInputElement>(null)
  const [drag, setDrag] = useState(false)
  const [busy, setBusy] = useState(false)
  const [res, setRes] = useState<{ name: string; local: string; server?: boolean | null; err?: string } | null>(null)

  const run = async (file?: File | null) => {
    if (!file) return
    if (file.type && file.type !== 'application/pdf' && !file.name.toLowerCase().endsWith('.pdf')) { setRes({ name: file.name, local: '', err: tv.notPdf }); return }
    setBusy(true); setRes(null)
    try {
      const local = await sha256Hex(await file.arrayBuffer())
      setRes({ name: file.name, local, server: undefined })
      const form = new FormData(); form.append('file', file)
      try {
        const r = await api<{ match: boolean; sha256: string }>(`/verify/${encodeURIComponent(id)}/check`, { method: 'POST', form })
        setRes({ name: file.name, local, server: !!r.match })
      } catch { setRes({ name: file.name, local, server: null }) }
    } finally { setBusy(false) }
  }
  const onDrop = (e: DragEvent) => { e.preventDefault(); setDrag(false); run(e.dataTransfer.files?.[0]) }
  const localMatch = res?.local && expected ? res.local.toLowerCase() === expected.toLowerCase() : undefined
  const match = res?.server ?? localMatch

  return (
    <section className="card p-5 md:p-6">
      <h2 className="font-semibold text-deep">{tv.checkT}</h2>
      <button type="button" onClick={() => input.current?.click()}
        onDragOver={e => { e.preventDefault(); setDrag(true) }} onDragLeave={() => setDrag(false)} onDrop={onDrop}
        className={`mt-3 w-full rounded-2xl border-2 border-dashed p-6 md:p-8 text-center transition-colors ${drag ? 'border-primary bg-primary-soft' : 'border-slate-300 hover:border-primary hover:bg-slate-50'}`}>
        {busy ? <span className="inline-flex items-center gap-2 text-sm"><Spinner />{tv.hashing}</span>
          : <><FileUp size={28} className="mx-auto text-primary" aria-hidden /><span className="block mt-2 font-medium">{tv.pick}</span><span className="block text-xs text-muted mt-1">{tv.checkSub}</span></>}
      </button>
      <input ref={input} type="file" accept="application/pdf,.pdf" className="sr-only" onChange={e => { run(e.target.files?.[0]); e.target.value = '' }} />
      {res && (
        <div className="mt-4 space-y-2 text-sm" aria-live="polite">
          {res.err ? <p className="text-rose-700">{res.err}</p> : <>
            <p className="text-xs text-muted break-all">{res.name}</p>
            <div><p className="label">{tv.localHash}</p><p className="font-mono text-[12px] break-all bg-surface-2 rounded-lg p-2.5 mt-1">{res.local}</p></div>
            {match !== undefined && (
              <p className={`flex items-start gap-2 rounded-xl p-3 font-medium ${match ? 'bg-emerald-50 text-emerald-900' : 'bg-rose-50 text-rose-900'}`}>
                {match ? <CheckCircle2 size={18} className="shrink-0 mt-0.5" /> : <XCircle size={18} className="shrink-0 mt-0.5" />}{match ? tv.match : tv.mismatch}
              </p>
            )}
            <p className="text-xs text-muted">{tv.serverCheck}: {res.server === undefined ? '...' : res.server === null ? tv.serverFail : res.server ? tv.status.valid : tv.mismatch.split(':')[0]}</p>
          </>}
        </div>
      )}
    </section>
  )
}
