import { useMeta } from '../meta'
import { useEffect, useState, type FormEvent, type ReactNode, type InputHTMLAttributes } from 'react'
import { Link, Navigate, useLocation, useNavigate, useSearchParams } from 'react-router-dom'
import { Coffee, Sprout, Shirt, Landmark, Eye, EyeOff, ArrowRight } from 'lucide-react'
import Logo from '../components/Logo'
import { Spinner } from '../components/ui'
import { useAuth, homeFor } from '../auth'
import { LangSwitch, useT } from '../i18n'
import type { Dict } from '../i18n/vi'

const demos = (a: Dict['auth']) => [
  { e: 'cafe@demo.trustledger.app', l: a.demoCafe, bank: false, i: Coffee },
  { e: 'produce@demo.trustledger.app', l: a.demoFarm, bank: false, i: Sprout },
  { e: 'fashion@demo.trustledger.app', l: a.demoFashion, bank: false, i: Shirt },
  { e: 'banker@greenbank.demo', l: a.demoBankA, bank: true, i: Landmark },
  { e: 'banker@starbank.demo', l: a.demoBankB, bank: true, i: Landmark },
]

const Shell = ({ children, title, sub }: { children: ReactNode; title: string; sub?: string }) => {
  const t = useT()
  const { pathname } = useLocation()
  useMeta(`${title} · TrustLedger`, undefined, pathname)
  return (
    <div className="min-h-[100dvh] grid place-items-center p-4 bg-transparent">
      <div className="fixed top-[max(.75rem,env(safe-area-inset-top))] right-3 z-10"><LangSwitch /></div>
      <div className="w-full max-w-md fade-in">
        <Link to="/" className="flex justify-center mb-5" aria-label={t.auth.home}><Logo size={48} text /></Link>
        <div className="card rounded-3xl p-6 shadow-sm"><h1 className="text-2xl font-semibold tracking-tight text-deep">{title}</h1>{sub && <p className="text-sm text-muted mt-1">{sub}</p>}<div className="mt-5">{children}</div></div>
      </div>
    </div>
  )
}

function Field({ id, label, type = 'text', ...p }: { id: string; label: string } & InputHTMLAttributes<HTMLInputElement>) {
  const [show, setShow] = useState(false)
  const t = useT()
  const pw = type === 'password'
  return (
    <div>
      <label htmlFor={id} className="text-sm font-medium text-slate-700">{label}</label>
      <div className="relative mt-1">
        <input id={id} type={pw && show ? 'text' : type} className={`input ${pw ? '!pr-10' : ''}`} {...p} />
        {pw && <button type="button" onClick={() => setShow(s => !s)} aria-label={show ? t.auth.hidePw : t.auth.showPw} className="absolute right-0 top-1/2 -translate-y-1/2 grid place-items-center h-11 w-11 text-ink-3">{show ? <EyeOff size={16} /> : <Eye size={16} />}</button>}
      </div>
    </div>
  )
}

const safeNext = (n: string | null) => (n && n.startsWith('/') && !n.startsWith('//') ? n : null)

export function Login() {
  const { user, login } = useAuth()
  const ta = useT().auth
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
    <Shell title={ta.loginTitle} sub={ta.loginSub}>
      <section id="demo" aria-labelledby="demo-h" className="scroll-mt-6">
        <p id="demo-h" className="text-sm font-semibold text-slate-800">{ta.demoTitle}</p>
        <p className="text-xs text-muted mb-2">{ta.demoSub}</p>
        <div className="grid gap-2">{demos(ta).map(d => (
          <button key={d.e} disabled={!!busy} onClick={() => go(d.e, 'Demo1234', d.e)} className="group flex items-center gap-3 rounded-xl border border-slate-200 bg-white px-3 py-2.5 text-left hover:border-primary hover:bg-blue-50/50 transition-colors disabled:opacity-60">
            <span className={`h-9 w-9 rounded-lg grid place-items-center shrink-0 ${!d.bank ? 'bg-blue-50 text-primary' : 'bg-emerald-50 text-emerald-700'}`}><d.i size={18} /></span>
            <span className="flex-1 min-w-0"><span className="block text-sm font-semibold">{d.l}</span><span className="block text-xs text-slate-600">{d.bank ? ta.roleBank : ta.roleHkd} · {d.e}</span></span>
            {busy === d.e ? <Spinner className="h-4 w-4 text-primary" /> : <ArrowRight size={16} className="text-slate-400 group-hover:text-primary" />}
          </button>))}</div>
      </section>
      <div className="flex items-center gap-3 my-5 text-xs text-muted"><span className="h-px flex-1 bg-slate-200" />{ta.or}<span className="h-px flex-1 bg-slate-200" /></div>
      <form onSubmit={submit} className="space-y-3" noValidate={false}>
        <Field id="l-email" label={ta.email} type="email" autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} required aria-invalid={!!err} />
        <Field id="l-pw" label={ta.password} type="password" autoComplete="current-password" value={pw} onChange={e => setPw(e.target.value)} required aria-invalid={!!err} />
        {err && <p role="alert" className="text-sm text-rose-700">{err}</p>}
        <button className="btn btn-primary w-full" disabled={!!busy}>{busy === 'form' && <Spinner />}{busy === 'form' ? ta.signingIn : ta.signIn}</button>
      </form>
      <p className="text-sm text-center mt-4 text-slate-600">{ta.noAccount} <Link to="/register" className="text-primary font-semibold">{ta.signUp}</Link></p>
    </Shell>
  )
}

export function Register() {
  const { register } = useAuth()
  const t = useT(), ta = t.auth
  const nav = useNavigate()
  const [sp] = useSearchParams()
  const planKey = (['free', 'pro', 'business'] as const).find(k => k === sp.get('plan'))
  const planIdx = planKey ? ['free', 'pro', 'business'].indexOf(planKey) : -1
  const planName = planIdx >= 0 ? t.pricing.plans[planIdx]?.name : undefined
  const [f, setF] = useState({ name: '', email: '', password: '', business_name: '', tax_code: '', industry_group: 1, agree: false })
  const [err, setErr] = useState(''); const [busy, setBusy] = useState(false)
  const set = (k: string, v: unknown) => setF(p => ({ ...p, [k]: v }))
  const submit = async (ev: FormEvent) => {
    ev.preventDefault(); setBusy(true); setErr('')
    try { const u = await register(planKey ? { ...f, plan: planKey } : f); nav(homeFor(u), { replace: true }) } catch (x) { setErr((x as Error).message) } finally { setBusy(false) }
  }
  return (
    <Shell title={ta.regTitle} sub={ta.regSub}>
      {planName && planKey !== 'free' && <p className="mb-3 rounded-lg border border-blue-200 bg-blue-50 px-3 py-2 text-sm text-slate-700" role="status"><span className="font-semibold text-primary">{ta.planChosen}: {planName}</span><br />{ta.planNote} <Link to="/pricing" className="text-primary underline">{ta.planChange}</Link></p>}
      <form onSubmit={submit} className="space-y-3">
        <Field id="r-name" label={ta.name} autoComplete="name" value={f.name} onChange={e => set('name', e.target.value)} required />
        <Field id="r-email" label={ta.email} type="email" autoComplete="email" value={f.email} onChange={e => set('email', e.target.value)} required />
        <Field id="r-pw" label={ta.pwMin} type="password" autoComplete="new-password" minLength={8} value={f.password} onChange={e => set('password', e.target.value)} required />
        <Field id="r-biz" label={ta.bizName} autoComplete="organization" value={f.business_name} onChange={e => set('business_name', e.target.value)} required />
        <Field id="r-tax" label={ta.taxCode} inputMode="numeric" value={f.tax_code} onChange={e => set('tax_code', e.target.value)} required />
        <div>
          <label htmlFor="r-ind" className="text-sm font-medium text-slate-700">{ta.industry}</label>
          <select id="r-ind" className="input mt-1" value={f.industry_group} onChange={e => set('industry_group', Number(e.target.value))}>
            {ta.groups.map((g, i) => <option key={i} value={i + 1}>{g}</option>)}
          </select>
        </div>
        <label className="flex gap-2 text-sm text-slate-600"><input type="checkbox" checked={f.agree} onChange={e => set('agree', e.target.checked)} required /> {ta.agree}</label>
        {err && <p role="alert" className="text-sm text-rose-700">{err}</p>}
        <button className="btn btn-primary w-full" disabled={busy || !f.agree}>{busy && <Spinner />}{busy ? ta.creating : ta.signUp}</button>
      </form>
      <p className="text-sm text-center mt-4 text-slate-600">{ta.haveAccount} <Link to="/login" className="text-primary font-semibold">{ta.signIn}</Link></p>
    </Shell>
  )
}
