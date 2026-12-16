import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, Printer, Users } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Grade, Skeleton, Locked, EmptyState, Badge } from '../components/ui'
import { PassportCard, Stress, type P } from '../components/PassportCard'
import { HealthView, type H } from '../components/HealthView'
import MonthlyChart, { type Month } from '../components/MonthlyChart'
import { daysLeft, fdate } from '../api'

interface Row { business_id: number | string; name: string; industry: string; score: number | null; grade: string | null; expires_at: string }
interface Detail { passport?: P; monthly?: Month[]; health?: H; consent?: { expires_at?: string; purpose?: string; scopes?: string[] } }

export function BankHome() {
  const f = useFetch<Row[]>('/bank/profiles')
  return (
    <>
      <PageTitle title="Hồ sơ khách hàng" sub="Chỉ hiển thị khách hàng đã cấp quyền cho ngân hàng bạn" />
      <Page f={f} skel={<Skeleton className="h-48" />}>{rows => !rows.length
        ? <Card><EmptyState icon={<Users size={22} />} title="Chưa có khách hàng nào cấp quyền" hint="Khi hộ kinh doanh chia sẻ hồ sơ với ngân hàng bạn, hồ sơ sẽ hiện ở đây." /></Card>
        : (
          <Card className="overflow-x-auto !p-0"><table className="w-full text-sm">
            <thead><tr className="text-left border-b border-slate-200"><th className="label py-3 px-4">Hộ kinh doanh</th><th className="label">Ngành</th><th className="label text-right">Điểm</th><th className="label text-center">Hạng</th><th className="label px-4">Quyền còn</th></tr></thead>
            <tbody>{rows.map(r => {
              const n = daysLeft(r.expires_at)
              return <tr key={r.business_id} className="border-b border-slate-100 last:border-0 hover:bg-blue-50/40"><td className="py-3 px-4"><Link to={`/bank/${r.business_id}`} className="font-semibold text-primary hover:underline">{r.name}</Link></td><td className="text-slate-600">{r.industry}</td><td className="text-right tabular-nums font-medium">{r.score == null ? '—' : Math.round(r.score)}</td><td className="text-center"><Grade g={r.grade ?? undefined} size="h-7 w-7 text-sm" /></td><td className="px-4"><Badge tone={n <= 14 ? 'warning' : 'success'}>{n} ngày · {fdate(r.expires_at)}</Badge></td></tr>
            })}</tbody></table></Card>
        )}</Page>
    </>
  )
}

export function BankDetail() {
  const { id } = useParams()
  const f = useFetch<Detail>(`/bank/profiles/${id}`)
  const back = <Link to="/bank" className="inline-flex items-center gap-1 text-sm text-primary mb-3 no-print"><ArrowLeft size={14} />Danh sách</Link>
  if (f.error?.status === 403) return <>{back}<Locked msg="Khách hàng chưa cấp quyền hoặc quyền đã hết hạn/bị thu hồi." /></>
  return (
    <>
      {back}
      <PageTitle title="Hồ sơ tín dụng" right={<button className="btn btn-primary no-print" onClick={() => window.print()}><Printer size={16} />In memo</button>} />
      <Page f={f} skel={<div className="space-y-3"><Skeleton className="h-56" /><Skeleton className="h-64" /></div>}>{d => (
        <div className="space-y-4">
          {d.passport && <PassportCard p={d.passport} />}
          {d.consent?.expires_at && <p className="text-xs text-muted">Quyền truy cập đến {fdate(d.consent.expires_at)} (còn {daysLeft(d.consent.expires_at)} ngày){d.consent.purpose ? ` · ${d.consent.purpose}` : ''}</p>}
          {d.passport && <Card><h2 className="text-base font-semibold mb-2">Lý do xếp hạng</h2><ul className="list-disc pl-5 text-sm space-y-1">{d.passport.reasons?.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>}
          {(d.monthly?.length ?? 0) > 0 && d.monthly && <Card><MonthlyChart data={d.monthly} /></Card>}
          {d.health && <HealthView d={d.health} />}
          {(!d.consent?.scopes || d.consent.scopes.includes('stress')) && <Stress path={`/bank/profiles/${id}/stress`} />}
        </div>
      )}</Page>
    </>
  )
}
