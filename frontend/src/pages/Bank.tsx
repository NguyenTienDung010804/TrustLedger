import { Link, useParams } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { ArrowLeft, Printer } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Grade, Skeleton, Locked } from '../components/ui'
import { PassportCard, Stress, type P } from './Passport'
import { HealthView, type H } from './Health'
import { fdate, short, vnd } from '../api'

interface Row { business_id: number | string; name: string; industry: string; score: number; grade: string; expires_at: string }
interface Detail { passport: P; monthly: { month: string; income: number; expense: number }[]; health: H; consent?: { expires_at?: string; purpose?: string; scopes?: string[] } }

export function BankHome() {
  const f = useFetch<Row[]>('/bank/profiles')
  return (
    <>
      <PageTitle title="Hồ sơ khách hàng" sub="Chỉ hiển thị khách hàng đã cấp quyền cho ngân hàng bạn" />
      <Page f={f} skel={<Skeleton className="h-48" />}>{rows => (
        <Card className="overflow-x-auto"><table className="w-full text-sm">
          <thead><tr className="text-left text-slate-500 border-b"><th className="py-2">Hộ kinh doanh</th><th>Ngành</th><th>Điểm</th><th>Hạng</th><th>Quyền hết hạn</th></tr></thead>
          <tbody>{rows.map(r => <tr key={r.business_id} className="border-b border-slate-100 hover:bg-blue-50/50"><td className="py-2.5"><Link to={`/bank/${r.business_id}`} className="font-semibold text-primary">{r.name}</Link></td><td>{r.industry}</td><td>{Math.round(r.score)}</td><td><Grade g={r.grade} size="h-7 w-7 text-sm" /></td><td>{fdate(r.expires_at)}</td></tr>)}</tbody></table>
          {!rows.length && <p className="p-4 text-slate-500">Chưa có khách hàng nào cấp quyền.</p>}</Card>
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
          <PassportCard p={d.passport} />
          {d.consent?.expires_at && <p className="text-xs text-slate-500">Quyền truy cập đến {fdate(d.consent.expires_at)}{d.consent.purpose ? ` · ${d.consent.purpose}` : ''}</p>}
          <Card><h2 className="font-semibold mb-2">Lý do xếp hạng</h2><ul className="list-disc pl-5 text-sm space-y-1">{d.passport.reasons?.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
          <Card><h2 className="font-semibold mb-3">Thu chi theo tháng</h2><div className="h-64"><ResponsiveContainer><BarChart data={d.monthly}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" /><XAxis dataKey="month" tick={{ fontSize: 11 }} tickFormatter={m => m.slice(5)} /><YAxis tick={{ fontSize: 11 }} tickFormatter={short} width={48} /><Tooltip formatter={v => vnd(Number(v))} /><Bar dataKey="income" name="Thu" fill="#2563EB" radius={[6, 6, 0, 0]} /><Bar dataKey="expense" name="Chi" fill="#06B6D4" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
          <HealthView d={d.health} />
          <Stress path={`/bank/profiles/${id}/stress`} />
        </div>
      )}</Page>
    </>
  )
}
