import { useEffect } from 'react'
import { Link, useParams } from 'react-router-dom'
import { BadgeCheck, Copy, SearchX, ShieldAlert, ShieldCheck } from 'lucide-react'
import Logo from '../components/Logo'
import { Grade, Skeleton, useFetch, useToast } from '../components/ui'
import { fdate, fdatetime } from '../api'
import { LangSwitch, useT } from '../i18n'

interface V { valid: boolean; id: string; business_name_masked?: string; issued_at?: string; valid_until?: string; sha256?: string; grade?: string; revoked?: boolean }

export default function Verify() {
  const { id = '' } = useParams()
  const t = useT(), tv = t.verify, toast = useToast()
  const f = useFetch<V>(`/verify/${encodeURIComponent(id)}`)
  useEffect(() => { document.title = `${tv.title} · TrustLedger` }, [tv.title])
  const d = f.data, notFound = f.error?.status === 404
  const ok = !!d?.valid && !d.revoked
  const copy = async () => { try { await navigator.clipboard.writeText(d?.sha256 ?? ''); toast(t.common.copied) } catch { toast(t.common.copyFail, false) } }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-bg to-cyan-50">
      <header className="max-w-2xl mx-auto flex items-center justify-between px-4 py-4">
        <Link to="/" aria-label="TrustLedger"><Logo size={30} text /></Link>
        <LangSwitch />
      </header>
      <main id="main" className="max-w-2xl mx-auto px-4 pb-16">
        <h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{tv.title}</h1>
        <p className="text-sm text-muted mt-1">{tv.sub}</p>

        <div className="card rounded-3xl mt-6 overflow-hidden shadow-xl" aria-live="polite" aria-busy={f.loading && !d}>
          {!d && !f.error && <div className="p-6 space-y-3"><Skeleton className="h-16" /><Skeleton className="h-32" /><span className="sr-only">{tv.checking}</span></div>}
          {(notFound || (f.error && !d)) && (
            <div className="p-6 md:p-8 text-center fade-in">
              <span className="mx-auto h-14 w-14 rounded-2xl bg-slate-100 text-slate-500 grid place-items-center"><SearchX size={28} /></span>
              <p className="mt-3 text-lg font-semibold">{notFound ? tv.notFound : f.error?.message}</p>
              <p className="text-sm text-muted mt-1">{tv.notFoundSub}</p>
              <p className="font-mono text-xs mt-3 break-all text-slate-500">{id}</p>
            </div>
          )}
          {d && (
            <div className="fade-in">
              <div className={`p-6 md:p-8 flex items-start gap-4 ${ok ? 'bg-emerald-50' : 'bg-rose-50'}`}>
                <span className={`h-14 w-14 rounded-2xl grid place-items-center shrink-0 text-white ${ok ? 'bg-emerald-600' : 'bg-rose-600'}`}>{ok ? <ShieldCheck size={30} /> : <ShieldAlert size={30} />}</span>
                <div className="min-w-0">
                  <p role="status" className={`text-xl font-semibold ${ok ? 'text-emerald-900' : 'text-rose-900'}`}>{ok ? tv.valid : d.revoked ? tv.revoked : tv.invalid}</p>
                  <p className={`text-sm mt-1 ${ok ? 'text-emerald-800' : 'text-rose-800'}`}>{ok ? tv.validSub : tv.invalidSub}</p>
                </div>
              </div>
              <dl className="p-6 md:p-8 grid sm:grid-cols-2 gap-4 text-sm">
                <div><dt className="label">{tv.id}</dt><dd className="font-mono font-semibold break-all mt-0.5">{d.id}</dd></div>
                <div><dt className="label">{tv.business}</dt><dd className="font-semibold mt-0.5">{d.business_name_masked ?? '-'}</dd></div>
                <div><dt className="label">{tv.grade}</dt><dd className="mt-1"><Grade g={d.grade} size="h-9 w-9 text-lg" /></dd></div>
                <div><dt className="label">{tv.issued}</dt><dd className="mt-0.5 tabular-nums">{fdatetime(d.issued_at) || '-'}</dd></div>
                <div><dt className="label">{tv.until}</dt><dd className="mt-0.5 tabular-nums">{fdate(d.valid_until) || '-'}</dd></div>
                {d.sha256 && <div className="sm:col-span-2">
                  <dt className="label flex items-center justify-between">{tv.hash}<button onClick={copy} className="inline-flex items-center gap-1 text-primary normal-case tracking-normal text-xs font-medium hover:underline"><Copy size={12} />{tv.copyHash}</button></dt>
                  <dd className="font-mono text-xs break-all bg-slate-50 rounded-lg p-2.5 ring-1 ring-slate-100 mt-1">{d.sha256}</dd>
                  <p className="text-xs text-muted mt-2">{tv.compare}</p>
                </div>}
              </dl>
            </div>
          )}
        </div>
        <p className="mt-4 text-xs text-muted flex items-center gap-1.5"><BadgeCheck size={14} />{tv.privacy}</p>
        <Link to="/" className="btn btn-ghost mt-6">{tv.back}</Link>
      </main>
    </div>
  )
}
