import { useMeta } from '../meta'
import { useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { vnd } from '../api'
import { BookOpen, ShieldCheck, KeyRound, Bot, Camera, FileUp, BadgeCheck, Clock, Eye, Undo2, ArrowRight, Store, Landmark, Check, Sparkles, Layers, SearchCheck, FileCheck2, Lock, Map as MapIcon } from 'lucide-react'
import Logo from '../components/Logo'
import { LangSwitch, useT } from '../i18n'

const Section = ({ id, eyebrow, title, sub, children, className = '' }: { id?: string; eyebrow?: string; title?: string; sub?: string; children: React.ReactNode; className?: string }) => (
  <section id={id} className={`scroll-mt-20 py-20 md:py-28 ${className}`}>
    <div className="max-w-6xl mx-auto px-4 md:px-6">
      {title && <div className="max-w-2xl mb-12">{eyebrow && <p className="eyebrow">{eyebrow}</p>}<h2 className="mt-2 text-3xl md:text-4xl font-semibold tracking-tight text-deep">{title}</h2>{sub && <p className="mt-3 text-slate-600 text-lg">{sub}</p>}</div>}
      {children}
    </div>
  </section>
)

function Spark({ className = '' }: { className?: string }) {
  const pts = [12, 18, 15, 24, 22, 30, 28, 36, 34, 42, 40, 48]
  const d = pts.map((v, i) => `${i ? 'L' : 'M'}${i * 20} ${56 - v}`).join(' ')
  return (
    <svg viewBox="0 0 220 60" className={className} aria-hidden>
      <defs><linearGradient id="spk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".45" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></linearGradient></defs>
      <path d={`${d} L220 60 L0 60Z`} fill="url(#spk)" /><path d={d} fill="none" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function ProductPreview() {
  const l = useT().landing
  return (
    <div className="relative mx-auto w-full max-w-md">
      <div className="absolute -inset-6 bg-gradient-to-tr from-accent/30 via-primary/20 to-transparent blur-3xl rounded-full" aria-hidden />
      <div className="relative rounded-3xl p-6 text-white bg-gradient-to-br from-deep via-primary to-accent shadow-2xl ring-1 ring-white/20">
        <div className="flex justify-between items-start">
          <div><p className="text-[11px] tracking-wider opacity-80">{l.pvTitle}</p><p className="text-lg font-semibold mt-1">{l.pvBiz}</p><p className="text-xs opacity-80">{l.pvSub}</p></div>
          <span className="h-14 w-14 rounded-2xl bg-emerald-600 grid place-items-center text-3xl font-bold ring-2 ring-white/40">B</span>
        </div>
        <div className="mt-5 flex items-end justify-between gap-4">
          <div><p className="text-xs opacity-75">{l.pvScore}</p><p className="text-4xl font-bold tabular-nums">91<span className="text-base font-medium opacity-70">/100</span></p></div>
          <Spark className="h-14 w-40" />
        </div>
        <div className="mt-4 rounded-2xl bg-white/15 p-3"><p className="text-xs opacity-80">{l.pvLimit}</p><p className="text-2xl font-bold tabular-nums">{vnd(128e6)}</p></div>
      </div>
      <div className="relative -mt-4 ml-auto mr-4 w-fit flex items-center gap-2 rounded-full bg-white px-3.5 py-2 text-xs font-medium text-slate-700 shadow-lg ring-1 ring-slate-200">
        <span className="h-2 w-2 rounded-full bg-emerald-500" />{l.pvShared}
      </div>
    </div>
  )
}

const stepIcons = [FileUp, BadgeCheck, KeyRound]
const secIcons = [KeyRound, Undo2, Clock, Eye]

export default function Landing() {
  const l = useT().landing, t = useT(), p = t.lp
  useMeta(l.docTitle, l.metaDesc, '/')
  const { hash } = useLocation()
  useEffect(() => {
    if (!hash) return
    const id = decodeURIComponent(hash.slice(1))
    const r = requestAnimationFrame(() => document.getElementById(id)?.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }))
    return () => cancelAnimationFrame(r)
  }, [hash])
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">{t.common.skip}</a>
      <header className="sticky top-0 z-30 bg-white/80 backdrop-blur border-b border-slate-200/70">
        <div className="max-w-6xl mx-auto flex items-center justify-between gap-4 px-4 md:px-6 h-16">
          <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
          <nav aria-label={l.navHome} className="hidden md:flex gap-7 text-sm font-medium text-slate-600">
            <a href="#tinh-nang" className="hover:text-primary">{l.features}</a><a href="#cach-hoat-dong" className="hover:text-primary">{l.how}</a><a href="#bao-mat" className="hover:text-primary">{l.security}</a><Link to="/pricing" className="hover:text-primary">{t.pricing.nav}</Link><Link to="/investors" className="hover:text-primary">{p.investors}</Link>
          </nav>
          <div className="flex items-center gap-2"><LangSwitch /><Link to="/login" className="btn btn-ghost !py-2">{l.login}</Link><Link to="/register" className="btn btn-primary !py-2 hidden sm:inline-flex">{l.start}</Link></div>
        </div>
      </header>

      <main id="main">
        <section className="relative overflow-hidden bg-gradient-to-b from-blue-50/70 to-white">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_80%_10%,rgba(6,182,212,.12),transparent_45%)]" aria-hidden />
          <div className="relative max-w-6xl mx-auto px-4 md:px-6 pt-14 pb-20 md:pt-24 md:pb-28 grid md:grid-cols-2 gap-12 items-center">
            <div>
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white ring-1 ring-blue-100 text-primary text-xs font-semibold shadow-sm"><Sparkles size={14} />{l.pill}</span>
              <h1 className="mt-5 text-5xl md:text-6xl font-semibold tracking-tight text-deep leading-[1.05]">{l.h1a}<br /><span className="bg-gradient-to-r from-primary to-accent bg-clip-text text-transparent">{l.h1b}</span></h1>
              <p className="mt-5 text-lg text-slate-600 max-w-lg">{l.lead}</p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link to="/register" className="btn btn-primary !px-6 !py-3 text-base">{l.start}<ArrowRight size={18} /></Link>
                <Link to="/login#demo" className="btn btn-ghost !px-6 !py-3 text-base">{l.demo}</Link>
              </div>
              <ul className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-sm text-slate-600">{l.checks.map(t => <li key={t} className="flex items-center gap-1.5"><Check size={16} className="text-emerald-600" />{t}</li>)}</ul>
            </div>
            <ProductPreview />
          </div>
        </section>

        <div className="border-y border-slate-200 bg-slate-50/60">
          <dl className="max-w-6xl mx-auto px-4 md:px-6 py-8 grid grid-cols-1 sm:grid-cols-3 gap-6 text-center">
            {l.stats.map(([v, x], i) => (
              <div key={x}><dt className="sr-only">{x}</dt><dd className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{v}{i === 0 && <sup className="text-sm text-slate-500">*</sup>}</dd><dd className="text-sm text-slate-600 mt-1">{x}</dd></div>
            ))}
          </dl>
          <p className="max-w-6xl mx-auto px-4 md:px-6 pb-4 -mt-2 text-xs text-slate-500 text-center">* {p.statSource}</p>
        </div>

        <Section id="cach-hoat-dong" eyebrow={l.how} title={l.howTitle} sub={l.howSub}>
          <ol className="grid md:grid-cols-3 gap-6">
            {l.steps.map((s, i) => { const I = stepIcons[i]; return (
              <li key={s.t} className="card p-6 relative">
                <span className="absolute top-6 right-6 text-5xl font-semibold text-slate-100 tabular-nums" aria-hidden>0{i + 1}</span>
                <span className="h-11 w-11 rounded-xl bg-blue-50 text-primary grid place-items-center"><I size={22} /></span>
                <h3 className="mt-4 text-lg font-semibold text-deep">{i + 1}. {s.t}</h3><p className="mt-2 text-slate-600 text-sm leading-relaxed">{s.d}</p>
              </li>
            ) })}
          </ol>
        </Section>

        <Section id="tinh-nang" eyebrow={l.features} title={l.featTitle} className="bg-slate-50/60">
          <div className="grid md:grid-cols-3 gap-4 md:auto-rows-[minmax(220px,auto)]">
            <div className="card p-6 md:col-span-2 flex flex-col md:flex-row gap-6 overflow-hidden">
              <div className="flex-1"><span className="h-10 w-10 rounded-xl bg-blue-50 text-primary grid place-items-center"><BookOpen size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">{l.f1t}</h3><p className="mt-2 text-sm text-slate-600">{l.f1d}</p></div>
              <div className="flex-1 rounded-2xl bg-slate-50 ring-1 ring-slate-200 p-3 text-xs space-y-2" aria-hidden>
                {([[1.5e6, 'text-emerald-700'], [-450e3, 'text-rose-700'], [2.3e6, 'text-emerald-700'], [-3e6, 'text-rose-700']] as [number, string][]).map(([v, c], i) => (
                  <div key={i} className="flex items-center justify-between rounded-lg bg-white px-3 py-2 ring-1 ring-slate-100"><span className="text-slate-700">{l.f1rows[i]}</span><span className={`font-semibold tabular-nums ${c}`}>{v > 0 ? '+' : '−'}{vnd(Math.abs(v))}</span></div>
                ))}
              </div>
            </div>
            <div className="card p-6"><span className="h-10 w-10 rounded-xl bg-cyan-50 text-cyan-700 grid place-items-center"><Camera size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">{l.f2t}</h3><p className="mt-2 text-sm text-slate-600">{l.f2d}</p></div>
            <div className="card p-6"><span className="h-10 w-10 rounded-xl bg-violet-50 text-violet-700 grid place-items-center"><Bot size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">{l.f3t}</h3><p className="mt-2 text-sm text-slate-600">{l.f3d}</p></div>
            <div className="card p-6 md:col-span-2 flex flex-col md:flex-row gap-6 items-center">
              <div className="flex-1"><span className="h-10 w-10 rounded-xl bg-emerald-50 text-emerald-700 grid place-items-center"><ShieldCheck size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">{l.f4t}</h3><p className="mt-2 text-sm text-slate-600">{l.f4d}</p></div>
              <div className="flex-1 w-full rounded-2xl bg-slate-50 ring-1 ring-slate-200 p-4" aria-hidden>
                {[86, 72, 91].map((v, i) => (
                  <div key={i} className="mb-3 last:mb-0"><div className="flex justify-between text-xs"><span className="text-slate-700">{l.f4bars[i]}</span><span className="text-slate-500 tabular-nums">{v}</span></div><div className="h-2 mt-1 rounded-full bg-slate-200"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: `${v}%` }} /></div></div>
                ))}
              </div>
            </div>
          </div>
        </Section>

        <Section id="cach-cham-diem" eyebrow={p.scoreEyebrow} title={p.scoreTitle} sub={p.scoreSub}>
          <div className="grid lg:grid-cols-3 gap-4">
            <div className="card p-6">
              <span className="h-10 w-10 rounded-xl bg-blue-50 text-primary grid place-items-center"><Layers size={20} /></span>
              <h3 className="mt-4 text-lg font-semibold text-deep">{p.tiersTitle}</h3>
              <ul className="mt-3 space-y-2">{p.tiers.map((x, i) => (
                <li key={x.k} className="flex gap-3 text-sm"><span className={`h-7 w-7 shrink-0 rounded-lg grid place-items-center font-bold text-white ${['bg-emerald-700', 'bg-primary', 'bg-amber-600', 'bg-slate-500'][i]}`}>{x.k}</span><span><span className="text-slate-800">{x.t}</span><span className="block text-xs text-slate-500 tabular-nums">{x.w}</span></span></li>
              ))}</ul>
              <p className="mt-3 text-xs text-slate-500">{p.tiersNote}</p>
            </div>
            {[{ i: SearchCheck, t: p.integTitle, d: p.integBody, pts: p.integPts, c: 'bg-violet-50 text-violet-700' }, { i: FileCheck2, t: p.cicTitle, d: p.cicBody, pts: p.cicPts, c: 'bg-emerald-50 text-emerald-700' }].map(b => (
              <div key={b.t} className="card p-6"><span className={`h-10 w-10 rounded-xl grid place-items-center ${b.c}`}><b.i size={20} /></span><h3 className="mt-4 text-lg font-semibold text-deep">{b.t}</h3><p className="mt-2 text-sm text-slate-600">{b.d}</p>
                <ul className="mt-3 space-y-1.5">{b.pts.map(x => <li key={x} className="flex gap-2 text-sm text-slate-700"><Check size={16} className="text-emerald-600 shrink-0 mt-0.5" />{x}</li>)}</ul></div>
            ))}
          </div>
          <Link to="/investors#method" className="mt-6 inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">{p.methodLink}<ArrowRight size={16} /></Link>
        </Section>

        <Section id="vi-du" eyebrow={p.caseEyebrow} title={p.caseTitle} sub={p.caseSub} className="bg-slate-50/60">
          <div className="grid lg:grid-cols-3 gap-4">
            <div className="card p-6 space-y-4">
              <span className="inline-flex px-2.5 py-0.5 rounded-full bg-amber-100 text-amber-800 text-xs font-semibold">{p.demoPill}</span>
              <div><p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{p.caseBefore}</p><p className="mt-1 text-sm text-slate-700">{p.caseBeforeTxt}</p></div>
              <div><p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">{p.caseAfter}</p><p className="mt-1 text-sm text-slate-700">{p.caseAfterTxt}</p></div>
              <Link to="/login#demo" className="btn btn-primary">{p.caseCta}<ArrowRight size={16} /></Link>
            </div>
            <div className="lg:col-span-2 card p-6">
              <dl className="grid grid-cols-2 sm:grid-cols-4 gap-x-4 gap-y-5">{p.caseStats.map(([v, x]) => (
                <div key={x} className="flex flex-col-reverse"><dt className="text-xs text-slate-600 mt-1">{x}</dt><dd className="text-xl font-semibold tracking-tight text-deep tabular-nums">{v}</dd></div>
              ))}</dl>
              <p className="mt-5 rounded-xl bg-blue-50 p-3 text-sm text-slate-700">{p.caseInsight}</p>
            </div>
          </div>
        </Section>
        <Section id="bao-mat" eyebrow={l.secEyebrow} title={l.secTitle} sub={l.secSub}>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {l.sec.map((x, i) => ({ ...x, i: secIcons[i] })).map(f => <div key={f.t} className="rounded-2xl p-5 ring-1 ring-slate-200"><f.i size={22} className="text-primary" /><h3 className="mt-3 font-semibold text-deep">{f.t}</h3><p className="mt-1 text-sm text-slate-600">{f.d}</p></div>)}
          </div>
        </Section>

        <Section eyebrow={l.valEyebrow} title={l.valTitle} className="bg-slate-50/60">
          <div className="grid md:grid-cols-2 gap-4">
            {[
              { i: Store, t: l.forHkd, c: 'bg-blue-50 text-primary', pts: l.forHkdPts },
              { i: Landmark, t: l.forBank, c: 'bg-emerald-50 text-emerald-700', pts: l.forBankPts },
            ].map(v => (
              <div key={v.t} className="card p-7"><span className={`h-11 w-11 rounded-xl grid place-items-center ${v.c}`}><v.i size={22} /></span><h3 className="mt-4 text-xl font-semibold text-deep">{v.t}</h3>
                <ul className="mt-4 space-y-2.5">{v.pts.map(p => <li key={p} className="flex gap-2 text-slate-700"><Check size={18} className="text-emerald-600 shrink-0 mt-0.5" />{p}</li>)}</ul></div>
            ))}
          </div>
        </Section>

        <Section id="tuan-thu" eyebrow={p.trustEyebrow} title={p.trustTitle} sub={p.trustSub}>
          <div className="grid md:grid-cols-2 gap-4">
            <div className="card p-6"><h3 className="flex items-center gap-2 font-semibold text-deep"><Lock size={18} className="text-emerald-700" />{p.nowTitle}</h3>
              <ul className="mt-3 space-y-2">{p.nowPts.map(x => <li key={x} className="flex gap-2 text-sm text-slate-700"><Check size={16} className="text-emerald-600 shrink-0 mt-0.5" />{x}</li>)}</ul></div>
            <div className="card p-6"><h3 className="flex items-center gap-2 font-semibold text-deep"><MapIcon size={18} className="text-slate-500" />{p.planTitle}</h3>
              <ul className="mt-3 space-y-2">{p.planPts.map(x => <li key={x} className="flex gap-2 text-sm text-slate-600"><Clock size={16} className="text-slate-500 shrink-0 mt-0.5" />{x}</li>)}</ul></div>
          </div>
          <p className="mt-4 text-sm text-slate-600">{p.trustNote}</p>
        </Section>

        <section className="px-4 md:px-6 pb-4">
          <div className="max-w-6xl mx-auto card p-6 md:p-8 flex flex-col md:flex-row md:items-center gap-4 justify-between">
            <div><p className="eyebrow">{p.priceEyebrow}</p><h2 className="mt-1 text-2xl font-semibold tracking-tight text-deep">{p.priceTitle}</h2><p className="mt-1 text-slate-600">{p.priceSub}</p></div>
            <Link to="/pricing" className="btn btn-primary shrink-0">{p.priceCta}<ArrowRight size={16} /></Link>
          </div>
        </section>
        <section className="px-4 md:px-6 py-20">
          <div className="max-w-6xl mx-auto rounded-3xl bg-gradient-to-br from-deep via-primary to-accent px-6 py-14 md:px-14 text-white text-center shadow-xl">
            <h2 className="text-3xl md:text-4xl font-semibold tracking-tight">{l.ctaTitle}</h2>
            <p className="mt-3 text-blue-50 max-w-xl mx-auto">{l.ctaSub}</p>
            <div className="mt-8 flex flex-wrap justify-center gap-3"><Link to="/register" className="btn bg-white text-deep !px-6 !py-3 hover:bg-blue-50">{l.start}</Link><Link to="/login#demo" className="btn !px-6 !py-3 ring-1 ring-white/60 text-white hover:bg-white/10">{l.demo}</Link></div>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200">
        <div className="max-w-6xl mx-auto px-4 md:px-6 py-12 grid grid-cols-2 md:grid-cols-4 gap-8 text-sm">
          <div className="col-span-2 md:col-span-1"><Logo size={28} text /><p className="mt-3 text-slate-600">{l.footTag}</p></div>
          <div><p className="font-semibold text-slate-900">{l.product}</p><ul className="mt-3 space-y-2 text-slate-600"><li><a href="#tinh-nang" className="hover:text-primary">{l.features}</a></li><li><a href="#cach-hoat-dong" className="hover:text-primary">{l.how}</a></li><li><Link to="/pricing" className="hover:text-primary">{t.pricing.nav}</Link></li><li><Link to="/login#demo" className="hover:text-primary">{l.tryIt}</Link></li><li><a href="#cach-cham-diem" className="hover:text-primary">{p.methodology}</a></li></ul></div>
          <div><p className="font-semibold text-slate-900">{l.legal}</p><ul className="mt-3 space-y-2 text-slate-600"><li><a href="#bao-mat" className="hover:text-primary">{l.terms}</a></li><li><a href="#bao-mat" className="hover:text-primary">{l.privacy}</a></li></ul></div>
          <div><p className="font-semibold text-slate-900">{l.contact}</p><ul className="mt-3 space-y-2 text-slate-600"><li>{l.support}</li><li><a href="mailto:partners@trustledger.app" className="hover:text-primary">{l.partner}</a></li><li><Link to="/investors" className="hover:text-primary">{p.investors}</Link></li></ul></div>
        </div>
        <p className="text-center text-xs text-slate-500 px-4 pb-2">{p.disclaimer}</p>
        <p className="text-center text-xs text-slate-500 pb-8">© {new Date().getFullYear()} TrustLedger. {l.rights}</p>
      </footer>
    </div>
  )
}
