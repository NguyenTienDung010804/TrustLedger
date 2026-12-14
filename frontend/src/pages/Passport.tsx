import { useState, type FormEvent } from 'react'
import { Printer } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Grade, Skeleton } from '../components/ui'
import { api, vnd } from '../api'

export interface P { business: { name: string; tax_code: string; industry: string }; score: number; grade: string; revenue_12m: number; avg_monthly_net: number; reasons: string[]; suggested_limit: number }
interface S { scenarios: { name: string; dscr: number; ok: boolean }[] }

export function PassportCard({ p }: { p: P }) {
  return (
    <div className="rounded-3xl p-6 text-white bg-gradient-to-br from-deep via-primary to-accent shadow-xl">
      <div className="flex justify-between items-start">
        <div><p className="text-xs opacity-80">HỘ CHIẾU TÍN DỤNG</p><h2 className="text-xl font-bold mt-1">{p.business.name}</h2><p className="text-xs opacity-80">MST {p.business.tax_code} · {p.business.industry}</p></div>
        <Grade g={p.grade} size="h-14 w-14 text-3xl" />
      </div>
      <div className="grid grid-cols-3 gap-3 mt-5 text-sm">
        <div><p className="opacity-70 text-xs">Điểm</p><p className="text-2xl font-extrabold">{Math.round(p.score)}</p></div>
        <div><p className="opacity-70 text-xs">Doanh thu 12 tháng</p><p className="font-bold">{vnd(p.revenue_12m)}</p></div>
        <div><p className="opacity-70 text-xs">Lãi ròng TB/tháng</p><p className="font-bold">{vnd(p.avg_monthly_net)}</p></div>
      </div>
      <div className="mt-4 rounded-2xl bg-white/15 p-3"><p className="text-xs opacity-80">Hạn mức đề xuất</p><p className="text-2xl font-extrabold">{vnd(p.suggested_limit)}</p></div>
    </div>
  )
}

export function Stress({ path }: { path: string }) {
  const [f, setF] = useState({ loan_amount: 200000000, months: 24, rate_pct: 12 })
  const [res, setRes] = useState<S | null>(null); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr('')
    try { setRes(await api<S>(path, { body: f })) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  const num = (k: keyof typeof f) => (e: { target: { value: string } }) => setF(p => ({ ...p, [k]: Number(e.target.value) }))
  return (
    <Card className="no-print">
      <h2 className="font-semibold mb-3">Thử khả năng trả nợ</h2>
      <form onSubmit={submit} className="grid sm:grid-cols-4 gap-3 items-end">
        <label className="text-xs text-slate-500">Số vay (₫)<input className="input mt-1" type="number" min={1} value={f.loan_amount} onChange={num('loan_amount')} /></label>
        <label className="text-xs text-slate-500">Kỳ hạn (tháng)<input className="input mt-1" type="number" min={1} value={f.months} onChange={num('months')} /></label>
        <label className="text-xs text-slate-500">Lãi suất (%/năm)<input className="input mt-1" type="number" step="0.1" min={0} value={f.rate_pct} onChange={num('rate_pct')} /></label>
        <button className="btn btn-primary" disabled={busy}>{busy ? 'Đang tính...' : 'Tính'}</button>
      </form>
      {err && <p className="text-sm text-red-600 mt-2">{err}</p>}
      {res && <div className="grid sm:grid-cols-3 gap-3 mt-4">{res.scenarios.map(s => (
        <div key={s.name} className={`rounded-2xl p-3 border ${s.ok ? 'bg-emerald-50 border-emerald-200' : 'bg-red-50 border-red-200'}`}>
          <p className="text-sm font-medium">{s.name}</p><p className="text-2xl font-bold">DSCR {s.dscr.toFixed(2)}</p><p className={`text-xs font-semibold ${s.ok ? 'text-emerald-700' : 'text-red-700'}`}>{s.ok ? 'Đạt' : 'Không đạt'}</p>
        </div>))}</div>}
    </Card>
  )
}

export default function Passport() {
  const f = useFetch<P>('/passport')
  return (
    <>
      <PageTitle title="Hộ chiếu tín dụng" right={<button className="btn btn-ghost no-print" onClick={() => window.print()}><Printer size={16} />In</button>} />
      <Page f={f} skel={<Skeleton className="h-64" />}>{p => (
        <div className="space-y-4">
          <PassportCard p={p} />
          <Card><h2 className="font-semibold mb-2">Lý do xếp hạng</h2><ul className="list-disc pl-5 text-sm space-y-1 text-slate-700">{p.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
          <Stress path="/passport/stress" />
        </div>
      )}</Page>
    </>
  )
}
