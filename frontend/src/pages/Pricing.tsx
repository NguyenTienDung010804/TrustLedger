import { useMeta } from '../meta'
import Icon3D from '../components/Icon3D'
import { useId, useState } from 'react'
import { Link } from 'react-router-dom'
import { Check, ChevronDown, ShieldCheck, Sparkles, QrCode, Mail } from 'lucide-react'
import Logo from '../components/Logo'
import { LangSwitch, useI18n } from '../i18n'

type Cycle = 'monthly' | 'yearly'
const PRICES = [
  { key: 'free', monthly: 0, yearly: 0, to: '/register' },
  { key: 'pro', monthly: 99000, yearly: 990000, to: '/register?plan=pro' },
  { key: 'business', monthly: 249000, yearly: 2490000, to: '/register?plan=business' },
]
const BANK_MAIL = 'mailto:partners@trustledger.app'

function FaqItem({ q, a }: { q: string; a: string }) {
  const [open, setOpen] = useState(false); const id = useId()
  return (
    <div className="border-b border-slate-200">
      <h3>
        <button type="button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(o => !o)}
          className="flex w-full items-center justify-between gap-4 py-5 text-left font-medium text-slate-900 hover:text-primary focus-visible:outline-2 focus-visible:outline-primary">
          {q}<ChevronDown size={18} aria-hidden className={`shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} />
        </button>
      </h3>
      <div id={id} role="region" hidden={!open} className="pb-5 pr-8 text-slate-600">{a}</div>
    </div>
  )
}

export default function Pricing() {
  const { t, lang } = useI18n(); const p = t.pricing, l = t.landing
  const [cycle, setCycle] = useState<Cycle>('yearly')
  const fmt = (n: number) => n.toLocaleString(lang === 'vi' ? 'vi-VN' : 'en-US')
  useMeta(p.docTitle, p.metaDesc, '/pricing')

  return (
    <div className="min-h-[100dvh] bg-white text-slate-900">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">{t.common.skip}</a>
      <header className="sticky top-0 z-30 border-b border-slate-200/70 bg-white/85 backdrop-blur">
        <div className="max-w-6xl mx-auto px-4 md:px-6 h-16 flex items-center justify-between gap-4">
          <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
          <nav aria-label="Primary" className="hidden md:flex items-center gap-6 text-sm text-slate-600">
            <Link to="/#tinh-nang" className="hover:text-primary">{l.features}</Link>
            <Link to="/pricing" aria-current="page" className="text-primary font-medium">{p.nav}</Link>
            <Link to="/#bao-mat" className="hover:text-primary">{l.security}</Link>
          </nav>
          <div className="flex items-center gap-2"><LangSwitch /><Link to="/login" className="btn btn-ghost !py-2">{l.login}</Link></div>
        </div>
      </header>

      <main id="main">
        <section className="pt-16 md:pt-24 pb-10 text-center px-4">
          <p className="eyebrow">{p.eyebrow}</p>
          <h1 className="mt-3 mx-auto max-w-3xl text-3xl md:text-5xl font-semibold tracking-tight text-deep text-balance">{p.title}</h1>
          <p className="mt-6 mx-auto w-fit flex items-center gap-2 rounded-full bg-emerald-50 px-4 py-2 text-sm text-emerald-800 ring-1 ring-emerald-200">
            <ShieldCheck size={16} aria-hidden />{p.fairBanner}
          </p>
          <div role="radiogroup" aria-label={p.billing} className="mt-8 inline-flex items-center rounded-full bg-slate-100 p-1 ring-1 ring-slate-200 text-sm font-medium">
            {(['monthly', 'yearly'] as Cycle[]).map(c => (
              <button key={c} type="button" role="radio" aria-checked={cycle === c} onClick={() => setCycle(c)}
                className={`px-4 py-2 rounded-full transition-colors ${cycle === c ? 'bg-white text-deep shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}>
                {c === 'monthly' ? p.monthly : p.yearly}
                {c === 'yearly' && <span className="ml-2 rounded-full bg-emerald-100 px-2 py-0.5 text-xs text-emerald-700">{p.save}</span>}
              </button>
            ))}
          </div>
        </section>

        <section aria-label={p.eyebrow} className="max-w-6xl mx-auto px-4 md:px-6">
          <div className="grid gap-6 md:grid-cols-3 items-stretch">
            {PRICES.map((pr, i) => {
              const plan = p.plans[i], hot = pr.key === 'pro'
              const price = cycle === 'yearly' ? pr.yearly : pr.monthly
              return (
                <article key={pr.key} aria-labelledby={`plan-${pr.key}`}
                  className={`relative flex flex-col rounded-3xl p-6 md:p-7 ${hot ? 'bg-white ring-2 ring-primary shadow-sm md:-my-3 md:py-10' : 'bg-white ring-1 ring-slate-200 shadow-sm'}`}>
                  {hot && <span className="absolute -top-3 left-7 inline-flex items-center gap-1 rounded-full bg-primary px-3 py-1 text-xs font-semibold text-white shadow"><Sparkles size={12} aria-hidden />{p.popular}</span>}
                  <h2 id={`plan-${pr.key}`} className="text-lg font-semibold">{plan.name}</h2>
                  <p className={`mt-2 text-sm min-h-10 text-slate-600`}>{plan.desc}</p>
                  <p className="mt-6 flex items-baseline gap-1.5">
                    <span className="text-4xl font-bold tabular-nums tracking-tight">{fmt(price)}</span>
                    <span className={`text-sm text-slate-500`}>{p.unit} {price ? (cycle === 'yearly' ? p.perYear : p.perMonth) : ''}</span>
                  </p>
                  <p className={`mt-1 h-5 text-xs text-slate-500`}>
                    {price === 0 ? p.free0 : cycle === 'yearly' ? p.yearlyEq(`${fmt(Math.round(pr.yearly / 12 / 100) * 100)} ${p.unit}`) : ''}
                  </p>
                  <Link to={pr.to} className={`btn mt-6 w-full justify-center !py-3 btn-primary`}>{plan.cta}</Link>
                  <ul className="mt-7 space-y-3 text-sm">
                    {plan.bullets.map(b => <li key={b} className="flex gap-2.5"><Check size={16} aria-hidden className={`mt-0.5 shrink-0 ${hot ? 'text-primary' : 'text-primary'}`} />{b}</li>)}
                  </ul>
                </article>
              )
            })}
          </div>
          <p className="mt-8 flex items-center justify-center gap-2 text-sm text-slate-600"><QrCode size={16} aria-hidden />{p.payNote}</p>
        </section>

        <section className="max-w-6xl mx-auto px-4 md:px-6 py-20">
          <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{p.compareTitle}</h2>
          <div className="md:hidden mt-6 rounded-2xl bg-surface divide-y divide-line">
            {p.matrix.map(row => (
              <div key={row[0]} className="p-4">
                <p className="font-semibold text-[15px]">{row[0]}</p>
                <dl className="mt-2 space-y-1.5 text-sm">{row.slice(1).map((v, j) => <div key={j} className="flex justify-between gap-3"><dt className={j === 1 ? 'text-primary font-medium' : 'text-ink-2'}>{p.plans[j].name}</dt><dd className="text-right text-ink">{v}</dd></div>)}</dl>
              </div>
            ))}
          </div>
          <div className="hidden md:block mt-8 rounded-2xl ring-1 ring-line bg-surface">
            <table className="w-full text-sm">
              <caption className="sr-only">{p.compareTitle}</caption>
              <thead>
                <tr>
                  <th scope="col" className="md:sticky md:top-16 z-10 bg-white/95 backdrop-blur text-left font-medium text-slate-500 p-4 border-b border-slate-200 w-[28%]">{p.feature}</th>
                  {PRICES.map((pr, i) => (
                    <th key={pr.key} scope="col" className={`md:sticky md:top-16 z-10 backdrop-blur text-left p-4 border-b border-slate-200 ${pr.key === 'pro' ? 'bg-blue-50/95 text-primary' : 'bg-white/95 text-slate-900'}`}>
                      <span className="block font-semibold">{p.plans[i].name}</span>
                      <span className="block text-xs font-normal text-slate-500 tabular-nums">{fmt(cycle === 'yearly' ? pr.yearly : pr.monthly)} {p.unit}{pr.monthly ? ` ${cycle === 'yearly' ? p.perYear : p.perMonth}` : ''}</span>
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {p.matrix.map(row => (
                  <tr key={row[0]} className="border-b border-slate-100 last:border-0">
                    <th scope="row" className="text-left font-medium text-slate-700 p-4 align-top">{row[0]}</th>
                    {row.slice(1).map((v, j) => <td key={j} className={`p-4 align-top text-slate-600 ${j === 1 ? 'bg-blue-50/40' : ''}`}>{v}</td>)}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-4 text-xs text-slate-500">{p.aiNote}</p>
        </section>

        <section className="bg-slate-50 py-20">
          <div className="max-w-6xl mx-auto px-4 md:px-6">
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{p.addonsTitle}</h2>
            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {p.addons.map(a => (
                <div key={a.name} className="rounded-2xl bg-white p-6 ring-1 ring-slate-200">
                  <h3 className="font-semibold text-slate-900">{a.name}</h3>
                  <p className="mt-2 text-2xl font-bold tabular-nums text-deep">{a.price} <span className="text-sm font-medium text-slate-500">{p.unit}</span></p>
                  <p className="mt-2 text-sm text-slate-600">{a.note}</p>
                </div>
              ))}
            </div>
            <div className="mt-8 flex flex-col md:flex-row md:items-center justify-between gap-4 rounded-3xl bg-deep p-7 text-white">
              <div><p className="text-sm font-semibold uppercase tracking-wider opacity-80">{p.launchTitle}</p><p className="mt-1 text-xl font-semibold">{p.launchBody}</p></div>
              <Link to="/register?plan=pro" className="btn bg-white text-deep hover:bg-blue-50 !px-6 !py-3 shrink-0">{p.launchCta}</Link>
            </div>
          </div>
        </section>

        <section className="max-w-6xl mx-auto px-4 md:px-6 py-20">
          <div className="flex items-start gap-3"><Icon3D name="bank" size={44} /><div>
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{p.banksTitle}</h2>
            <p className="mt-2 text-slate-600">{p.banksSub}</p></div></div>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {p.banks.map(b => (
              <article key={b.name} className="flex flex-col rounded-3xl p-7 ring-1 ring-slate-200">
                <h3 className="text-lg font-semibold text-deep">{b.name}</h3>
                <dl className="mt-4 space-y-3 text-sm flex-1">
                  {b.vals.map((v, i) => <div key={i}><dt className="text-xs text-slate-500">{p.bankRows[i]}</dt><dd className="text-slate-800">{v}</dd></div>)}
                </dl>
                <a href={BANK_MAIL} className="btn btn-ghost mt-6 w-full justify-center ring-1 ring-slate-300"><Mail size={16} aria-hidden />{p.bankCta}</a>
              </article>
            ))}
          </div>
          <p className="mt-4 text-xs text-slate-500">{p.bankFootnote}</p>
        </section>

        <section className="bg-deep text-white py-20">
          <div className="max-w-4xl mx-auto px-4 md:px-6">
            <h2 className="text-2xl md:text-3xl font-semibold tracking-tight flex items-center gap-3"><Icon3D name="shield" size={40} />{p.fairTitle}</h2>
            <ol className="mt-8 grid gap-4 sm:grid-cols-2">
              {p.fair.map((f, i) => <li key={i} className="flex gap-3 rounded-2xl bg-white/10 p-4 text-sm"><span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-white text-deep text-xs font-bold">{i + 1}</span>{f}</li>)}
            </ol>
          </div>
        </section>

        <section className="max-w-3xl mx-auto px-4 md:px-6 py-20">
          <h2 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{p.faqTitle}</h2>
          <div className="mt-6 border-t border-slate-200">{p.faq.map(([q, a]) => <FaqItem key={q} q={q} a={a} />)}</div>
          <div className="mt-12 rounded-2xl bg-slate-50 p-6 ring-1 ring-slate-200">
            <h3 className="font-semibold flex items-center gap-2 text-slate-900"><Icon3D name="qr" size={32} />{p.payTitle}</h3>
            <ul className="mt-3 space-y-2 text-sm text-slate-600">{p.pay.map(x => <li key={x} className="flex gap-2"><Check size={16} aria-hidden className="mt-0.5 text-primary shrink-0" />{x}</li>)}</ul>
            <p className="mt-3 text-sm text-slate-500">{p.payNote}</p>
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 py-8 text-center text-sm text-slate-500">
        <Link to="/" className="hover:text-primary">TrustLedger</Link> · <Link to="/pricing" className="hover:text-primary">{p.nav}</Link> · <a href={BANK_MAIL} className="hover:text-primary">partners@trustledger.app</a>
      </footer>
    </div>
  )
}
