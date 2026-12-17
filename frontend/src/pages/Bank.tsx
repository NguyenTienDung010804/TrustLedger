import { Link, useParams } from 'react-router-dom'
import Icon3D from '../components/Icon3D'
import { ArrowLeft, Clock } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Grade, Skeleton, Locked, EmptyState, Badge } from '../components/ui'
import { PassportView, Stress, type P } from '../components/PassportView'
import { HealthView, type H } from '../components/HealthView'
import MonthlyChart, { type Month } from '../components/MonthlyChart'
import { daysLeft, fdate } from '../api'
import { useI18n } from '../i18n'

interface Row { business_id: number | string; name: string; industry: string; score: number | null; grade: string | null; expires_at: string }
interface Detail { passport?: P; monthly?: Month[]; health?: H; consent?: { expires_at?: string; purpose?: string; scopes?: string[] } }

export function BankHome() {
  const { t, lang } = useI18n(), tb = t.bank
  const f = useFetch<Row[]>(`/bank/profiles?lang=${lang}`)
  return (
    <>
      <PageTitle title={tb.title} sub={tb.sub} />
      <Page f={f} skel={<Skeleton className="h-48" />}>{rows => !rows.length
        ? <Card><EmptyState icon={<Icon3D name="user" size={60} />} title={tb.empty} hint={tb.emptyHint} /></Card>
        : (<>
          <Card className="hidden md:block overflow-x-auto !p-0"><table className="w-full text-sm">
            <thead><tr className="text-left border-b border-slate-200"><th className="label py-3 px-4">{tb.biz}</th><th className="label">{tb.industry}</th><th className="label text-right">{tb.score}</th><th className="label text-center">{tb.grade}</th><th className="label px-4">{tb.access}</th></tr></thead>
            <tbody>{rows.map(r => {
              const n = daysLeft(r.expires_at)
              return <tr key={r.business_id} className="border-b border-slate-100 last:border-0 hover:bg-blue-50/40 transition-colors"><td className="py-3 px-4"><Link to={`/bank/${r.business_id}`} className="font-semibold text-primary hover:underline">{r.name}</Link></td><td className="text-slate-600">{r.industry}</td><td className="text-right tabular-nums font-medium">{r.score == null ? '-' : Math.round(r.score)}</td><td className="text-center"><Grade g={r.grade ?? undefined} size="h-7 w-7 text-sm" /></td><td className="px-4"><Badge tone={n <= 14 ? 'warning' : 'success'}>{tb.daysUntil(n, fdate(r.expires_at))}</Badge></td></tr>
            })}</tbody></table></Card>
          <ul className="md:hidden space-y-2">{rows.map(r => {
            const n = daysLeft(r.expires_at)
            return <li key={r.business_id}><Link to={`/bank/${r.business_id}`} className="card p-4 flex items-center gap-3 active:bg-blue-50/50"><Grade g={r.grade ?? undefined} size="h-10 w-10 text-lg" /><span className="flex-1 min-w-0"><span className="block font-semibold text-primary truncate">{r.name}</span><span className="block text-xs text-muted truncate">{r.industry}</span></span><span className="text-right"><span className="block font-semibold tabular-nums">{r.score == null ? '-' : Math.round(r.score)}</span><Badge tone={n <= 14 ? 'warning' : 'success'}>{t.common.days(n)}</Badge></span></Link></li>
          })}</ul>
        </>)}</Page>
    </>
  )
}

export function BankDetail() {
  const { id } = useParams()
  const { t, lang } = useI18n(), tb = t.bank
  const f = useFetch<Detail>(`/bank/profiles/${id}?lang=${lang}`)
  const back = <Link to="/bank" className="inline-flex items-center gap-1 text-sm text-primary mb-3 no-print hover:underline"><ArrowLeft size={14} />{tb.list}</Link>
  if (f.error?.status === 403) return <>{back}<Locked msg={tb.locked} /></>
  return (
    <>
      {back}
      <PageTitle title={tb.detail} />
      <Page f={f} skel={<div className="space-y-3"><Skeleton className="h-72 !rounded-3xl" /><Skeleton className="h-64" /></div>}>{d => {
        const canCic = !d.consent?.scopes || d.consent.scopes.includes('passport')
        const canStress = !d.consent?.scopes || d.consent.scopes.includes('stress')
        const note = d.consent?.expires_at
          ? <p className="text-xs text-muted flex items-center gap-1.5"><Clock size={14} />{tb.accessUntil(fdate(d.consent.expires_at), daysLeft(d.consent.expires_at))}{d.consent.purpose ? ` · ${d.consent.purpose}` : ''}</p>
          : undefined
        return (
          <div className={`space-y-4 transition-opacity duration-200 ${f.loading ? 'opacity-70' : ''}`}>
            {d.passport
              ? <PassportView p={d.passport} pdfPath={`/bank/profiles/${id}/pdf`} stressPath={canStress ? `/bank/profiles/${id}/stress` : undefined} monthly={d.monthly} extra={note} audience="bank" showCic={canCic} />
              : <>{note}<Card><p className="text-sm text-muted">{tb.noPassport}</p></Card>
                {(d.monthly?.length ?? 0) > 0 && <Card><MonthlyChart data={d.monthly!} /></Card>}
                {canStress && <Stress path={`/bank/profiles/${id}/stress`} />}</>}
            {d.health && <HealthView d={d.health} />}
          </div>
        )
      }}</Page>
    </>
  )
}
