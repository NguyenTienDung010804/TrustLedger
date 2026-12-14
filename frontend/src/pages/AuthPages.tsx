import { useState, type FormEvent, type ReactNode } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import Logo from '../components/Logo'
import { useAuth, homeFor } from '../auth'

const demos = [
  { e: 'cafe@demo.vn', l: 'Quán cà phê (HKD)' },
  { e: 'nongsan@demo.vn', l: 'Nông sản (HKD)' },
  { e: 'thoitrang@demo.vn', l: 'Thời trang (HKD)' },
  { e: 'canbo@nganhangxanh.vn', l: 'Ngân hàng Xanh' },
  { e: 'canbo@nganhangsao.vn', l: 'Ngân hàng Sao' },
]

const Shell = ({ children, title }: { children: ReactNode; title: string }) => (
  <div className="min-h-screen grid place-items-center p-4 bg-gradient-to-br from-blue-50 via-bg to-cyan-50">
    <div className="w-full max-w-md">
      <Link to="/" className="flex justify-center mb-4"><Logo size={56} text /></Link>
      <div className="glass rounded-3xl p-6"><h1 className="text-xl font-bold text-deep mb-4">{title}</h1>{children}</div>
    </div>
  </div>
)

export function Login() {
  const { user, login } = useAuth()
  const nav = useNavigate()
  const [email, setEmail] = useState(''); const [pw, setPw] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  if (user) return <Navigate to={homeFor(user)} replace />
  const go = async (e: string, p: string) => {
    setBusy(true); setErr('')
    try { const u = await login(e, p); nav(homeFor(u), { replace: true }) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  const submit = (ev: FormEvent) => { ev.preventDefault(); go(email, pw) }
  return (
    <Shell title="Đăng nhập">
      <form onSubmit={submit} className="space-y-3">
        <input className="input" type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} required />
        <input className="input" type="password" placeholder="Mật khẩu" value={pw} onChange={e => setPw(e.target.value)} required />
        {err && <p className="text-sm text-red-600">{err}</p>}
        <button className="btn btn-primary w-full" disabled={busy}>{busy ? 'Đang đăng nhập...' : 'Đăng nhập'}</button>
      </form>
      <p className="text-sm text-center mt-3 text-slate-600">Chưa có tài khoản? <Link to="/register" className="text-primary font-semibold">Đăng ký</Link></p>
      <div className="mt-5 pt-4 border-t">
        <p className="text-xs font-semibold text-slate-500 mb-2">Tài khoản demo (1 chạm)</p>
        <div className="grid gap-2">{demos.map(d => <button key={d.e} disabled={busy} onClick={() => go(d.e, 'Demo1234')} className="btn btn-ghost !justify-between text-left"><span>{d.l}</span><span className="text-xs text-slate-400 font-normal">{d.e}</span></button>)}</div>
      </div>
    </Shell>
  )
}

export function Register() {
  const { register } = useAuth()
  const nav = useNavigate()
  const [f, setF] = useState({ name: '', email: '', password: '', business_name: '', tax_code: '', industry_group: 1, agree: false })
  const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const set = (k: string, v: unknown) => setF(p => ({ ...p, [k]: v }))
  const submit = async (ev: FormEvent) => {
    ev.preventDefault(); setBusy(true); setErr('')
    try { const u = await register(f); nav(homeFor(u), { replace: true }) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  return (
    <Shell title="Tạo tài khoản">
      <form onSubmit={submit} className="space-y-3">
        <input className="input" placeholder="Họ tên" value={f.name} onChange={e => set('name', e.target.value)} required />
        <input className="input" type="email" placeholder="Email" value={f.email} onChange={e => set('email', e.target.value)} required />
        <input className="input" type="password" placeholder="Mật khẩu (tối thiểu 8 ký tự)" minLength={8} value={f.password} onChange={e => set('password', e.target.value)} required />
        <input className="input" placeholder="Tên hộ kinh doanh" value={f.business_name} onChange={e => set('business_name', e.target.value)} required />
        <input className="input" placeholder="Mã số thuế" value={f.tax_code} onChange={e => set('tax_code', e.target.value)} required />
        <select className="input" value={f.industry_group} onChange={e => set('industry_group', Number(e.target.value))}>
          <option value={1}>Nhóm 1: Phân phối, bán lẻ</option><option value={2}>Nhóm 2: Dịch vụ, xây dựng</option><option value={3}>Nhóm 3: Sản xuất, vận tải</option><option value={4}>Nhóm 4: Khác</option>
        </select>
        <label className="flex gap-2 text-sm text-slate-600"><input type="checkbox" checked={f.agree} onChange={e => set('agree', e.target.checked)} required /> Tôi đồng ý điều khoản sử dụng</label>
        {err && <p className="text-sm text-red-600">{err}</p>}
        <button className="btn btn-primary w-full" disabled={busy || !f.agree}>{busy ? 'Đang tạo...' : 'Đăng ký'}</button>
      </form>
      <p className="text-sm text-center mt-3 text-slate-600">Đã có tài khoản? <Link to="/login" className="text-primary font-semibold">Đăng nhập</Link></p>
    </Shell>
  )
}
