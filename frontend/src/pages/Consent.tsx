import { useState, type FormEvent } from 'react'
import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { api, fdate } from '../api'

interface C { id: number | string; bank_id: number | string; bank_name: string; scopes: string[]; purpose: string; expires_at: string; revoked_at?: string | null; active: boolean }
const SCOPES = [
  { k: 'passport', l: 'Hộ chiếu tín dụng' }, { k: 'monthly', l: 'Thu chi theo tháng' }, { k: 'health', l: 'Sức khỏe tài chính' }, { k: 'transactions', l: 'Chi tiết giao dịch' },
]

export default function Consent() {
  const list = useFetch<C[]>('/consents')
  const banks = useFetch<{ id: number | string; name: string }[]>('/banks')
  const [bank, setBank] = useState(''); const [scopes, setScopes] = useState<string[]>(['passport']); const [days, setDays] = useState(90); const [purpose, setPurpose] = useState('Xét duyệt khoản vay')
  const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr(''); setBusy(true)
    try { await api('/consents', { body: { bank_id: isNaN(Number(bank)) ? bank : Number(bank), scopes, purpose, days } }); list.reload() } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  const revoke = async (id: C['id']) => { try { await api(`/consents/${id}/revoke`, { method: 'POST' }); list.reload() } catch (x) { setErr((x as Error).message) } }
  const tog = (k: string) => setScopes(s => s.includes(k) ? s.filter(x => x !== k) : [...s, k])
  return (
    <>
      <PageTitle title="Chia sẻ với ngân hàng" sub="Bạn có thể thu hồi quyền bất cứ lúc nào" />
      <div className="grid md:grid-cols-2 gap-4">
        <Card>
          <h2 className="font-semibold mb-3">Cấp quyền mới</h2>
          <form onSubmit={submit} className="space-y-3">
            <select className="input" value={bank} onChange={e => setBank(e.target.value)} required><option value="">Chọn ngân hàng</option>{banks.data?.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}</select>
            <div className="grid grid-cols-2 gap-2">{SCOPES.map(s => <label key={s.k} className="flex gap-2 text-sm items-center"><input type="checkbox" checked={scopes.includes(s.k)} onChange={() => tog(s.k)} />{s.l}</label>)}</div>
            <input className="input" value={purpose} onChange={e => setPurpose(e.target.value)} placeholder="Mục đích" required />
            <label className="text-xs text-slate-500">Số ngày hiệu lực (tối đa 180)<input className="input mt-1" type="number" min={1} max={180} value={days} onChange={e => setDays(Math.min(180, Number(e.target.value)))} /></label>
            {err && <p className="text-sm text-red-600">{err}</p>}
            <button className="btn btn-primary w-full" disabled={busy || !bank || !scopes.length}>Cấp quyền</button>
          </form>
        </Card>
        <div className="space-y-3">
          <Page f={list} skel={<Skeleton className="h-40" />}>{cs => cs.length === 0 ? <Card><p className="text-sm text-slate-500">Chưa chia sẻ với ngân hàng nào.</p></Card> : <>{cs.map(c => (
            <Card key={c.id}>
              <div className="flex justify-between items-start gap-2"><div><p className="font-semibold">{c.bank_name}</p><p className="text-xs text-slate-500">{c.purpose}</p></div>
                <span className={`text-xs px-2 py-0.5 rounded-full ${c.active ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-200 text-slate-600'}`}>{c.active ? 'Đang hiệu lực' : c.revoked_at ? 'Đã thu hồi' : 'Hết hạn'}</span></div>
              <p className="text-xs text-slate-500 mt-2">Phạm vi: {c.scopes.join(', ')} · Hết hạn {fdate(c.expires_at)}</p>
              {c.active && <button className="btn btn-ghost !text-red-600 mt-2 !py-1.5" onClick={() => revoke(c.id)}>Thu hồi</button>}
            </Card>))}</>}</Page>
        </div>
      </div>
    </>
  )
}
