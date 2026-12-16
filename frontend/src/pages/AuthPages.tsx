import { useEffect, useState, type FormEvent, type ReactNode, type InputHTMLAttributes } from 'react'
import { Link, Navigate, useNavigate, useSearchParams } from 'react-router-dom'
import { Coffee, Sprout, Shirt, Landmark, Eye, EyeOff, ArrowRight } from 'lucide-react'
import Logo from '../components/Logo'
import { Spinner } from '../components/ui'
import { useAuth, homeFor } from '../auth'

const demos = [
  { e: 'cafe@demo.vn', l: 'Quán cà phê', r: 'Hộ kinh doanh', i: Coffee },
  { e: 'nongsan@demo.vn', l: 'Nông sản', r: 'Hộ kinh doanh', i: Sprout },
  { e: 'thoitrang@demo.vn', l: 'Thời trang', r: 'Hộ kinh doanh', i: Shirt },
  { e: 'canbo@nganhangxanh.vn', l: 'Ngân hàng Xanh', r: 'Cán bộ tín dụng', i: Landmark },
  { e: 'canbo@nganhangsao.vn', l: 'Ngân hàng Sao', r: 'Cán bộ tín dụng', i: Landmark },
]

const Shell = ({ children, title, sub }: { children: ReactNode; title: string; sub?: string }) => {
  useEffect(() => { document.title = `${title} · TrustLedger` }, [title])
  return (
    <div className="min-h-screen grid place-items-center p-4 bg-gradient-to-br from-blue-50 via-bg to-cyan-50">
      <div className="w-full max-w-md">
        <Link to="/" className="flex justify-center mb-5" aria-label="Trang chủ TrustLedger"><Logo size={48} text /></Link>
        <div className="card rounded-3xl p-6 shadow-xl"><h1 className="text-2xl font-semibold tracking-tight text-deep">{title}</h1>{sub && <p className="text-sm text-muted mt-1">{sub}</p>}<div className="mt-5">{children}</div></div>
      </div>
    </div>
  )
}

function Field({ id, label, type = 'text', ...p }: { id: string; label: string } & InputHTMLAttributes<HTMLInputElement>) {
  const [show, setShow] = useState(false)
  const pw = type === 'password'
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>
      <div className="relative mt-1">
        <input id={id} type={pw && show ? 'text' : type} className={`input ${pw ? '!pr-10' : ''}`} {...p} />
        {pw && <button type="button" onClick={() => setShow(s => !s)} aria-label={show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'} className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 text-slate-500">{show ? <EyeOff size={16} /> : <Eye size={16} />}</button>}
      </div>
    </div>
  )
}

const safeNext = (n: string | null) => (n && n.startsWith('/') && !n.startsWith('//') ? n : null)

export function Login() {
  const { user, login } = useAuth()
  const nav = useNavigate()
  const [sp] = useSearchParams()
  const next = safeNext(sp.get('next'))
  const [email, setEmail] = useState(''); const [pw, setPw] = useState(''); const [err, setErr] = useState(''); const [busy, setBusy] = useState<string | null>(null)
  useEffect(() => { if (location.hash === '#demo') document.getElementById('demo')?.scrollIntoView({ block: 'center' }) }, [])
  if (user) return <Navigate to={homeFor(user)} replace />
  const go = async (e: string, p: string, key: string) => {
    setBusy(key); setErr('')
    try {
      const u = await login(e, p)
      const home = homeFor(u)
      nav(next && next.startsWith(home) ? next : home, { replace: true })
    } catch (x) { setErr((x as Error).message) } finally { setBusy(null) }
  }
  const submit = (ev: FormEvent) => { ev.preventDefault(); go(email, pw, 'form') }
  return (
    <Shell title="Đăng nhập" sub="Chào mừng trở lại TrustLedger">
      <section id="demo" aria-labelledby="demo-h" className="scroll-mt-6">
        <p id="demo-h" className="text-sm font-semibold text-slate-800">Dùng thử 1 chạm</p>
        <p className="text-xs text-muted mb-2">Tài khoản demo có sẵn 12 tháng dữ liệu</p>
        <div className="grid gap-2">{demos.map(d => (
          <button key={d.e} disabled={!!busy} onClick={() => go(d.e, 'Demo1234', d.e)} className="group flex items-center gap-3 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-left hover:border-primary hover:bg-blue-50/50 transition-colors disabled:opacity-60">
            <span className={`h-9 w-9 rounded-lg grid place-items-center shrink-0 ${d.r === 'Hộ kinh doanh' ? 'bg-blue-50 text-primary' : 'bg-emerald-50 text-emerald-700'}`}><d.i size={18} /></span>
            <span className="flex-1 min-w-0"><span className="block text-sm font-semibold">{d.l}</span><span className="block text-xs text-slate-600">{d.r} · {d.e}</span></span>
            {busy === d.e ? <Spinner className="h-4 w-4 text-primary" /> : <ArrowRight size={16} className="text-slate-400 group-hover:text-primary" />}
          </button>))}</div>
      </section>
      <div className="flex items-center gap-3 my-5 text-xs text-muted"><span className="h-px flex-1 bg-slate-200" />hoặc đăng nhập bằng email<span className="h-px flex-1 bg-slate-200" /></div>
      <form onSubmit={submit} className="space-y-3" noValidate={false}>
        <Field id="l-email" label="Email" type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} required aria-invalid={!!err} />
        <Field id="l-pw" label="Mật khẩu" type="password" autoComplete="current-password" value={pw} onChange={e => setPw(e.target.value)} required aria-invalid={!!err} />
        {err && <p role="alert" className="text-sm text-rose-700">{err}</p>}
        <button className="btn btn-primary w-full" disabled={!!busy}>{busy === 'form' && <Spinner />}{busy === 'form' ? 'Đang đăng nhập...' : 'Đăng nhập'}</button>
      </form>
      <p className="text-sm text-center mt-4 text-slate-600">Chưa có tài khoản? <Link to="/register" className="text-primary font-semibold">Đăng ký</Link></p>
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
    <Shell title="Tạo tài khoản" sub="Miễn phí cho hộ kinh doanh">
      <form onSubmit={submit} className="space-y-3">
        <Field id="r-name" label="Họ tên" autoComplete="name" value={f.name} onChange={e => set('name', e.target.value)} required />
        <Field id="r-email" label="Email" type="email" autoComplete="email" value={f.email} onChange={e => set('email', e.target.value)} required />
        <Field id="r-pw" label="Mật khẩu (tối thiểu 8 ký tự)" type="password" autoComplete="new-password" minLength={8} value={f.password} onChange={e => set('password', e.target.value)} required />
        <Field id="r-biz" label="Tên hộ kinh doanh" autoComplete="organization" value={f.business_name} onChange={e => set('business_name', e.target.value)} required />
        <Field id="r-tax" label="Mã số thuế" inputMode="numeric" value={f.tax_code} onChange={e => set('tax_code', e.target.value)} required />
        <div>
          <label htmlFor="r-ind" className="text-sm font-medium text-slate-700">Nhóm ngành</label>
          <select id="r-ind" className="input mt-1" value={f.industry_group} onChange={e => set('industry_group', Number(e.target.value))}>
            <option value={1}>Nhóm 1: Phân phối, bán lẻ</option><option value={2}>Nhóm 2: Dịch vụ, xây dựng</option><option value={3}>Nhóm 3: Sản xuất, vận tải</option><option value={4}>Nhóm 4: Khác</option>
          </select>
        </div>
        <label className="flex gap-2 text-sm text-slate-600"><input type="checkbox" checked={f.agree} onChange={e => set('agree', e.target.checked)} required /> Tôi đồng ý điều khoản sử dụng</label>
        {err && <p role="alert" className="text-sm text-rose-700">{err}</p>}
        <button className="btn btn-primary w-full" disabled={busy || !f.agree}>{busy && <Spinner />}{busy ? 'Đang tạo...' : 'Đăng ký'}</button>
      </form>
      <p className="text-sm text-center mt-4 text-slate-600">Đã có tài khoản? <Link to="/login" className="text-primary font-semibold">Đăng nhập</Link></p>
    </Shell>
  )
}
