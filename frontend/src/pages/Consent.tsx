import { useState, type FormEvent } from 'react'
import { KeyRound, ShieldCheck } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Badge, Button, EmptyState, useToast, invalidate } from '../components/ui'
import { api, daysLeft, fdate } from '../api'

interface C { id: number | string; bank_id: number | string; bank_name: string; scopes: string[]; purpose: string; expires_at: string; created_at?: string; revoked_at?: string | null; active: boolean }
const SCOPES = [
  { k: 'passport', l: 'Hộ chiếu tín dụng' }, { k: 'monthly', l: 'Thu chi theo tháng' }, { k: 'health', l: 'Sức khỏe tài chính' }, { k: 'stress', l: 'Thử khả năng trả nợ' },
]
const scopeLabel = (k: string) => SCOPES.find(s => s.k === k)?.l ?? k
const PRESETS = [30, 90, 180]
const endDate = (days: number) => new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(Date.now() + days * 864e5))

function ConsentItem({ c, onRevoke }: { c: C; onRevoke: (id: C['id']) => Promise<void> }) {
  const [ask, setAsk] = useState(false); const [busy, setBusy] = useState(false)
  const left = daysLeft(c.expires_at)
  const total = c.created_at ? Math.max(1, Math.ceil((+new Date(c.expires_at) - +new Date(c.created_at)) / 864e5)) : 180
  return (
    <Card>
      <div className="flex justify-between items-start gap-2">
        <div className="min-w-0"><p className="font-semibold">{c.bank_name}</p><p className="text-xs text-muted">{c.purpose}</p></div>
        <Badge tone={c.active ? 'success' : 'neutral'}>{c.active ? 'Đang hiệu lực' : c.revoked_at ? 'Đã thu hồi' : 'Hết hạn'}</Badge>
      </div>
      <div className="flex flex-wrap gap-1.5 mt-3">{c.scopes.map(s => <Badge key={s} tone="primary">{scopeLabel(s)}</Badge>)}</div>
      {c.active && (
        <div className="mt-3">
          <div className="flex justify-between text-xs text-muted mb-1"><span>Còn {left} ngày</span><span>Hết hạn {fdate(c.expires_at)}</span></div>
          <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden"><div className={`h-full rounded-full ${left <= 14 ? 'bg-amber-500' : 'bg-primary'}`} style={{ width: `${Math.min(100, (left / total) * 100)}%` }} /></div>
        </div>
      )}
      {!c.active && <p className="text-xs text-muted mt-2">{c.revoked_at ? `Thu hồi ngày ${fdate(c.revoked_at)}` : `Hết hạn ${fdate(c.expires_at)}`}</p>}
      {c.active && (ask
        ? <div className="mt-3 flex flex-wrap items-center gap-2 rounded-xl bg-rose-50 p-2.5"><span className="text-sm text-rose-800 flex-1">Chắc chắn thu hồi? Ngân hàng sẽ mất quyền xem ngay.</span>
            <button className="btn btn-ghost !py-1.5" onClick={() => setAsk(false)} disabled={busy}>Hủy</button>
            <Button variant="danger" className="!py-1.5" loading={busy} onClick={async () => { setBusy(true); await onRevoke(c.id); setBusy(false); setAsk(false) }}>Thu hồi</Button></div>
        : <button className="btn btn-ghost !text-rose-700 mt-3 !py-1.5" onClick={() => setAsk(true)}>Thu hồi quyền</button>)}
    </Card>
  )
}

export default function Consent() {
  const list = useFetch<C[]>('/consents')
  const banks = useFetch<{ id: number | string; name: string }[]>('/banks')
  const toast = useToast()
  const [bank, setBank] = useState(''); const [scopes, setScopes] = useState<string[]>(['passport']); const [days, setDays] = useState(90); const [purpose, setPurpose] = useState('Xét duyệt khoản vay')
  const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault(); setBusy(true)
    try { await api('/consents', { body: { bank_id: isNaN(Number(bank)) ? bank : Number(bank), scopes, purpose, days } }); toast('Đã cấp quyền cho ngân hàng'); setBank(''); list.reload() }
    catch (x) { toast((x as Error).message, false) } finally { setBusy(false) }
  }
  const revoke = async (id: C['id']) => {
    try { await api(`/consents/${id}/revoke`, { method: 'POST' }); toast('Đã thu hồi quyền'); invalidate('/bank'); list.reload() }
    catch (x) { toast((x as Error).message, false) }
  }
  const tog = (k: string) => setScopes(s => s.includes(k) ? s.filter(x => x !== k) : [...s, k])
  return (
    <>
      <PageTitle title="Chia sẻ với ngân hàng" sub="Bạn chọn ai được xem, xem gì và trong bao lâu. Thu hồi bất cứ lúc nào." />
      <div className="grid md:grid-cols-2 gap-4 items-start">
        <Card>
          <h2 className="text-base font-semibold mb-3">Cấp quyền mới</h2>
          <form onSubmit={submit} className="space-y-4">
            <div><label htmlFor="c-bank" className="text-sm font-medium">Ngân hàng</label>
              <select id="c-bank" className="input mt-1" value={bank} onChange={e => setBank(e.target.value)} required><option value="">Chọn ngân hàng</option>{banks.data?.map(b => <option key={b.id} value={b.id}>{b.name}</option>)}</select></div>
            <fieldset><legend className="text-sm font-medium mb-1.5">Dữ liệu được xem</legend>
              <div className="grid grid-cols-2 gap-2">{SCOPES.map(s => <label key={s.k} className={`flex gap-2 text-sm items-center rounded-xl border px-3 py-2 cursor-pointer ${scopes.includes(s.k) ? 'border-primary bg-blue-50' : 'border-slate-200'}`}><input type="checkbox" checked={scopes.includes(s.k)} onChange={() => tog(s.k)} />{s.l}</label>)}</div></fieldset>
            <div><label htmlFor="c-purpose" className="text-sm font-medium">Mục đích</label><input id="c-purpose" className="input mt-1" value={purpose} onChange={e => setPurpose(e.target.value)} required /></div>
            <fieldset><legend className="text-sm font-medium mb-1.5">Thời hạn (tối đa 180 ngày)</legend>
              <div className="flex gap-2">{PRESETS.map(p => <button type="button" key={p} aria-pressed={days === p} onClick={() => setDays(p)} className={`flex-1 rounded-xl border px-3 py-2 text-sm font-medium ${days === p ? 'border-primary bg-primary text-white' : 'border-slate-200 text-slate-700'}`}>{p} ngày</button>)}</div>
              <p className="text-xs text-muted mt-1.5">Tự động hết hạn ngày {endDate(days)}</p></fieldset>
            <Button className="w-full" loading={busy} disabled={!bank || !scopes.length}>Cấp quyền</Button>
          </form>
        </Card>
        <div className="space-y-3">
          <Page f={list} skel={<Skeleton className="h-40" />}>{cs => cs.length === 0
            ? <Card><EmptyState icon={<KeyRound size={22} />} title="Chưa chia sẻ với ngân hàng nào" hint="Dữ liệu của bạn chỉ được chia sẻ khi bạn đồng ý." /></Card>
            : <>{cs.map(c => <ConsentItem key={c.id} c={c} onRevoke={revoke} />)}</>}</Page>
          <p className="flex items-center gap-2 text-xs text-muted px-1"><ShieldCheck size={14} />Quyền tự hết hạn, ngân hàng không thể gia hạn thay bạn.</p>
        </div>
      </div>
    </>
  )
}
