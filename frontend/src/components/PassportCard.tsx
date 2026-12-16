import { useState, type FormEvent } from 'react'
import { Card, Grade, Button } from './ui'
import { api, vnd, num } from '../api'

export interface P { business: { name: string; tax_code: string; industry: string }; score: number; grade: string; revenue_12m: number; avg_monthly_net: number; reasons: string[]; suggested_limit: number }
interface S { scenarios: { name: string; dscr: number; ok: boolean }[] }

export function PassportCard({ p }: { p: P }) {
  return (
    <div className="rounded-3xl p-6 text-white bg-gradient-to-br from-deep via-primary to-accent shadow-xl">
      <div className="flex justify-between items-start gap-3">
        <div className="min-w-0"><p className="text-xs tracking-wider opacity-80">HỘ CHIẾU TÍN DỤNG</p><h2 className="text-xl font-semibold mt-1 truncate">{p.business.name}</h2><p className="text-xs opacity-80">MST {p.business.tax_code} · {p.business.industry}</p></div>
        <Grade g={p.grade} size="h-14 w-14 text-3xl ring-2 ring-white/40" />
      </div>
      <div className="grid grid-cols-3 gap-3 mt-5 text-sm">
        <div><p className="opacity-75 text-xs">Điểm</p><p className="text-2xl font-bold tabular-nums">{Math.round(p.score)}</p></div>
        <div><p className="opacity-75 text-xs">Doanh thu 12 tháng</p><p className="font-semibold tabular-nums">{vnd(p.revenue_12m)}</p></div>
        <div><p className="opacity-75 text-xs">Lãi ròng TB/tháng</p><p className="font-semibold tabular-nums">{vnd(p.avg_monthly_net)}</p></div>
      </div>
      <div className="mt-4 rounded-2xl bg-white/15 p-3"><p className="text-xs opacity-80">Hạn mức đề xuất</p><p className="text-2xl font-bold tabular-nums">{vnd(p.suggested_limit)}</p></div>
    </div>
  )
}

const presets = [100e6, 200e6, 500e6]
export function Stress({ path }: { path: string }) {
  const [f, setF] = useState({ loan_amount: 200000000, months: 24, rate_pct: 12 })
  const [res, setRes] = useState<S | null>(null); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true); setErr('')
    try { setRes(await api<S>(path, { body: f })) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  const numIn = (k: 'months' | 'rate_pct') => (e: { target: { value: string } }) => setF(p => ({ ...p, [k]: Number(e.target.value) }))
  return (
    <Card className="no-print">
      <h2 className="text-base font-semibold mb-3">Thử khả năng trả nợ</h2>
      <form onSubmit={submit} className="grid sm:grid-cols-4 gap-3 items-end">
        <div>
          <label htmlFor="loan" className="text-xs font-medium text-slate-600">Số vay (₫)</label>
          <input id="loan" className="input mt-1 tabular-nums" inputMode="numeric" value={f.loan_amount ? num(f.loan_amount) : ''} onChange={e => setF(p => ({ ...p, loan_amount: Number(e.target.value.replace(/\D/g, '')) || 0 }))} />
          <div className="flex gap-1 mt-1.5">{presets.map(v => <button type="button" key={v} onClick={() => setF(p => ({ ...p, loan_amount: v }))} className={`text-xs px-2 py-0.5 rounded-full ${f.loan_amount === v ? 'bg-primary text-white' : 'bg-slate-100 text-slate-700'}`}>{v / 1e6}tr</button>)}</div>
        </div>
        <label className="text-xs font-medium text-slate-600 self-start">Kỳ hạn (tháng)<input className="input mt-1" type="number" min={1} value={f.months} onChange={numIn('months')} /></label>
        <label className="text-xs font-medium text-slate-600 self-start">Lãi suất (%/năm)<input className="input mt-1" type="number" step="0.1" min={0} value={f.rate_pct} onChange={numIn('rate_pct')} /></label>
        <Button className="self-start sm:mt-5" loading={busy} disabled={!f.loan_amount}>{busy ? 'Đang tính...' : 'Tính'}</Button>
      </form>
      {err && <p role="alert" className="text-sm text-red-600 mt-2">{err}</p>}
      {res && <div className="grid sm:grid-cols-3 gap-3 mt-4">{res.scenarios.map(s => (
        <div key={s.name} className={`rounded-2xl p-3 border ${s.ok ? 'bg-emerald-50 border-emerald-200' : 'bg-rose-50 border-rose-200'}`}>
          <p className="text-sm font-medium">{s.name}</p><p className="text-2xl font-semibold tabular-nums">DSCR {s.dscr.toLocaleString('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</p>
          <p className="text-xs text-slate-600">Thu nhập gấp {s.dscr.toLocaleString('vi-VN', { maximumFractionDigits: 2 })} lần tiền trả nợ</p>
          <p className={`text-xs font-semibold mt-1 ${s.ok ? 'text-emerald-700' : 'text-rose-700'}`}>{s.ok ? 'Đạt' : 'Không đạt'}</p>
        </div>))}</div>}
    </Card>
  )
}
