import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Check, Mail, ShieldAlert, UserRound } from 'lucide-react'
import Logo from '../components/Logo'
import { LangSwitch, useT } from '../i18n'
import { useMeta } from '../meta'

const MAIL = 'mailto:partners@trustledger.app?subject=TrustLedger%20investor%20inquiry'

function Pill({ tone, children }: { tone: 'demo' | 'verify'; children: React.ReactNode }) {
  return <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-semibold align-middle ${tone === 'demo' ? 'bg-amber-100 text-amber-800' : 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'}`}>{children}</span>
}

const Block = ({ id, title, children, note }: { id?: string; title: string; children: React.ReactNode; note?: React.ReactNode }) => (
  <section id={id} className="scroll-mt-20 py-12 border-t border-slate-200 first:border-t-0">
    <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{title}</h2>
    {note && <p className="mt-2 text-sm text-slate-600">{note}</p>}
    <div className="mt-6">{children}</div>
  </section>
)

const Bullets = ({ items }: { items: string[] }) => (
  <ul className="space-y-2.5">{items.map(x => <li key={x} className="flex gap-2 text-slate-700"><Check size={18} className="text-emerald-600 shrink-0 mt-0.5" />{x}</li>)}</ul>
)

export default function Investors() {
  const t = useT(), v = t.inv, p = t.lp
  useMeta(v.docTitle, v.metaDesc, '/investors')
  useEffect(() => { if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView() }, [])
  return (
    <div className="min-h-screen bg-white text-slate-900">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">{t.common.skip}</a>
      <header className="sticky top-0 z-30 bg-white/80 backdrop-blur border-b border-slate-200/70">
        <div className="max-w-5xl mx-auto flex items-center justify-between gap-4 px-4 md:px-6 h-16">
          <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
          <nav aria-label={p.investors} className="hidden md:flex gap-7 text-sm font-medium text-slate-600">
            <Link to="/" className="hover:text-primary">{t.landing.navHome}</Link><Link to="/pricing" className="hover:text-primary">{t.pricing.nav}</Link><a href="#method" className="hover:text-primary">{p.methodology}</a>
          </nav>
          <div className="flex items-center gap-2"><LangSwitch /><Link to="/login#demo" className="btn btn-primary !py-2">{v.ctaDemo}</Link></div>
        </div>
      </header>

      <main id="main" tabIndex={-1} className="max-w-5xl mx-auto px-4 md:px-6">
        <section className="pt-14 pb-10">
          <p className="eyebrow">{v.eyebrow}</p>
          <h1 className="mt-3 text-4xl md:text-5xl font-semibold tracking-tight text-deep leading-[1.1]">{v.title}</h1>
          <p className="mt-5 text-lg text-slate-600 max-w-3xl">{v.lead}</p>
          <div className="mt-7 flex flex-wrap gap-3">
            <Link to="/login#demo" className="btn btn-primary !px-5 !py-2.5">{v.ctaDemo}<ArrowRight size={16} /></Link>
            <a href={MAIL} className="btn btn-ghost !px-5 !py-2.5"><Mail size={16} />{v.ctaContact}</a>
          </div>
          <p className="mt-6 inline-flex items-start gap-2 rounded-xl bg-amber-50 ring-1 ring-amber-200 px-3 py-2 text-sm text-amber-900"><ShieldAlert size={16} className="shrink-0 mt-0.5" />{v.statusNote}</p>
        </section>

        <Block title={v.problemT}><Bullets items={v.problem} /></Block>

        <Block title={v.marketT}>
          <dl className="grid sm:grid-cols-3 gap-4">{v.market.map(m => (
            <div key={m.l} className="card p-5 flex flex-col-reverse"><dt className="text-sm text-slate-600 mt-1">{m.l}<span className="block text-xs text-slate-500 mt-1">{m.s} {m.verify && <Pill tone="verify">{p.verifyPill}</Pill>}</span></dt><dd className="text-2xl font-semibold text-deep tabular-nums">{m.v}</dd></div>
          ))}</dl>
          <p className="mt-6 text-slate-700">{v.whyNow}</p>
          <p className="mt-1 text-xs text-slate-500">{v.whyNowSrc} <Pill tone="verify">{p.verifyPill}</Pill></p>
          <p className="mt-4 text-sm text-slate-600">{v.sizing}</p>
        </Block>

        <Block title={v.solutionT}>
          <ol className="grid sm:grid-cols-2 gap-4">{v.solution.map((s, i) => (
            <li key={s.t} className="card p-5"><p className="text-xs font-semibold text-primary tabular-nums">0{i + 1}</p><h3 className="mt-1 font-semibold text-deep">{s.t}</h3><p className="mt-1 text-sm text-slate-600">{s.d}</p></li>
          ))}</ol>
        </Block>

        <Block id="method" title={p.scoreTitle} note={p.scoreSub}>
          <div className="grid md:grid-cols-2 gap-4">
            <div className="card p-5"><h3 className="font-semibold text-deep">{p.tiersTitle}</h3>
              <ul className="mt-3 space-y-2 text-sm">{p.tiers.map(x => <li key={x.k} className="flex gap-3"><span className="font-bold text-primary w-4">{x.k}</span><span>{x.t} <span className="text-xs text-slate-500">({x.w})</span></span></li>)}</ul>
              <p className="mt-3 text-xs text-slate-500">{p.tiersNote}</p></div>
            <div className="card p-5 space-y-3"><h3 className="font-semibold text-deep">{p.integTitle}</h3><p className="text-sm text-slate-600">{p.integBody}</p><h3 className="font-semibold text-deep pt-2">{p.cicTitle}</h3><p className="text-sm text-slate-600">{p.cicBody}</p></div>
          </div>
          <p className="mt-4 text-sm text-slate-600">{p.trustNote}</p>
        </Block>

        <Block title={v.tractionT} note={<><Pill tone="demo">{p.demoPill}</Pill> {v.tractionNote}</>}>
          <dl className="grid sm:grid-cols-2 lg:grid-cols-5 gap-4">{v.traction.map(([a, b]) => (
            <div key={b} className="card p-4 flex flex-col-reverse"><dt className="text-sm text-slate-600 mt-1">{b}</dt><dd className="text-xl font-semibold text-deep">{a}</dd></div>
          ))}</dl>
          <div className="mt-6 card p-5">
            <p className="text-sm font-semibold text-deep">{p.caseTitle} <Pill tone="demo">{p.demoPill}</Pill></p>
            <dl className="mt-3 grid grid-cols-2 sm:grid-cols-4 gap-4">{p.caseStats.slice(0, 4).map(([a, b]) => <div key={b} className="flex flex-col-reverse"><dt className="text-xs text-slate-600">{b}</dt><dd className="font-semibold text-deep tabular-nums">{a}</dd></div>)}</dl>
          </div>
        </Block>

        <Block title={v.modelT}><Bullets items={v.model} /><Link to="/pricing" className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">{p.priceCta}<ArrowRight size={16} /></Link></Block>
        <Block title={v.moatT}><Bullets items={v.moat} /></Block>
        <Block title={v.regT} note={<>{v.regNote} <Pill tone="verify">{p.verifyPill}</Pill></>}><Bullets items={v.reg} /></Block>

        <Block title={v.roadT}>
          <ol className="grid sm:grid-cols-3 gap-4">{v.road.map(([a, b]) => <li key={a} className="card p-5"><p className="text-xs font-semibold uppercase tracking-wide text-primary">{a}</p><p className="mt-1 text-sm text-slate-700">{b}</p></li>)}</ol>
        </Block>

        <Block title={v.riskT}>
          <div className="overflow-x-auto"><table className="w-full text-sm text-left">
            <tbody className="divide-y divide-slate-200">{v.risks.map(([a, b]) => <tr key={a}><th scope="row" className="py-3 pr-4 font-semibold text-deep align-top w-1/3">{a}</th><td className="py-3 text-slate-700">{b}</td></tr>)}</tbody>
          </table></div>
        </Block>

        <Block title={v.teamT} note={v.team}>
          <div className="grid sm:grid-cols-3 gap-4">{[0, 1, 2].map(i => <div key={i} className="rounded-2xl border border-dashed border-slate-300 p-5 flex items-center gap-3 text-sm text-slate-500"><UserRound size={28} aria-hidden />{v.teamSlot}</div>)}</div>
        </Block>

        <Block title={v.contactT}>
          <p className="text-slate-700">{v.contact}</p>
          <div className="mt-5 flex flex-wrap gap-3"><a href={MAIL} className="btn btn-primary"><Mail size={16} />{v.ctaContact}</a><Link to="/login#demo" className="btn btn-ghost">{v.ctaDemo}</Link></div>
        </Block>
      </main>

      <footer className="border-t border-slate-200 py-8 text-center text-xs text-slate-500 px-4">
        <p>{p.disclaimer}</p>
        <p className="mt-1">© {new Date().getFullYear()} TrustLedger. {t.landing.rights}</p>
      </footer>
    </div>
  )
}
