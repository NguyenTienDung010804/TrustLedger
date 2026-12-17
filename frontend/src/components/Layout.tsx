import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import Icon3D, { type Icon3DName } from './Icon3D'
import { LayoutDashboard, Plus, Upload, Receipt, TrendingUp, HeartPulse, ShieldCheck, BadgeCheck, BookOpen, KeyRound, Bot, LogOut, Landmark, MoreHorizontal, Sparkles, ChevronRight } from 'lucide-react'
import { Suspense, useEffect, useRef, useState } from 'react'
import Logo from './Logo'
import { useAuth } from '../auth'
import { RouteSkeleton, clearCache } from './ui'
import { preload } from '../routes'
import { LangSwitch, useT } from '../i18n'
import type { Dict } from '../i18n/vi'

type Item = { to: string; label: string; short: string; icon: typeof Bot; i3: Icon3DName; end?: boolean; main?: boolean }
type N = Dict['nav']
const hkd = (n: N): Item[] => [
  { to: '/app', label: n.dashboard, short: n.dashboard, icon: LayoutDashboard, i3: 'home', end: true, main: true },
  { to: '/app/transactions', label: n.transactions, short: n.transactions, icon: Receipt, i3: 'receipt', main: true },
  { to: '/app/upload', label: n.upload, short: n.upload, icon: Upload, i3: 'upload', main: true },
  { to: '/app/passport', label: n.passport, short: n.passportShort, icon: BadgeCheck, i3: 'passport', main: true },
  { to: '/app/forecast', label: n.forecast, short: n.forecast, icon: TrendingUp, i3: 'growth' },
  { to: '/app/health', label: n.health, short: n.health, icon: HeartPulse, i3: 'checklist' },
  { to: '/app/trust', label: n.trust, short: n.trust, icon: ShieldCheck, i3: 'shield' },
  { to: '/app/books', label: n.books, short: n.books, icon: BookOpen, i3: 'ledger' },
  { to: '/app/consent', label: n.consent, short: n.consentShort, icon: KeyRound, i3: 'consent' },
  { to: '/app/agents', label: n.agents, short: n.agents, icon: Bot, i3: 'tax' },
  { to: '/app/assistant', label: n.assistant, short: n.assistantShort, icon: Sparkles, i3: 'assistant' },
]
const bank = (n: N): Item[] => [{ to: '/bank', label: n.bankProfiles, short: n.bankShort, icon: Landmark, i3: 'bank', end: true }]

const titleFor = (path: string, items: Item[]) =>
  [...items].sort((a, b) => b.to.length - a.to.length).find(i => path === i.to || path.startsWith(i.to + '/'))?.label ?? 'TrustLedger'

export default function Layout({ kind }: { kind: 'hkd' | 'bank' }) {
  const { user, logout } = useAuth()
  const t = useT()
  const nav = useNavigate()
  const { pathname } = useLocation()
  const firstNav = useRef(true)
  useEffect(() => { if (firstNav.current) { firstNav.current = false; return } document.getElementById('main')?.focus({ preventScroll: true }) }, [pathname])
  const [more, setMore] = useState(false)
  const [menu, setMenu] = useState(false)
  const sheetRef = useRef<HTMLDivElement>(null)
  const items = kind === 'hkd' ? hkd(t.nav) : bank(t.nav)
  const extra = items.filter(i => !i.main)
  const moreActive = extra.some(i => pathname === i.to || pathname.startsWith(i.to + '/'))
  const out = () => { logout(); clearCache(); nav('/login') }
  const warm = (to: string) => ({ onMouseEnter: () => preload(to), onTouchStart: () => preload(to), onFocus: () => preload(to) })

  useEffect(() => { setMore(false); setMenu(false) }, [pathname])
  useEffect(() => {
    if (!more && !menu) return
    const k = (e: KeyboardEvent) => { if (e.key === 'Escape') { setMore(false); setMenu(false) } }
    window.addEventListener('keydown', k)
    const prev = document.body.style.overflow
    if (more) document.body.style.overflow = 'hidden'
    if (more) sheetRef.current?.querySelector<HTMLElement>('a')?.focus()
    return () => { window.removeEventListener('keydown', k); document.body.style.overflow = prev }
  }, [more, menu])

  const link = ({ isActive }: { isActive: boolean }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? 'bg-primary-soft text-primary' : 'text-ink-2 hover:bg-surface-2 hover:text-ink'}`
  const initial = (user?.name || user?.email || '?').trim().charAt(0).toUpperCase()

  return (
    <div className="min-h-[100dvh] md:flex">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">{t.common.skip}</a>
      <aside className="no-print hidden md:flex w-60 shrink-0 flex-col gap-0.5 p-4 bg-surface border-r border-line sticky top-0 h-screen">
        <div className="mb-5 px-2 flex items-center justify-between gap-2"><Logo text /></div>
        <nav aria-label={t.nav.main} className="flex flex-col gap-1">
          {items.map(i => <NavLink key={i.to} to={i.to} end={i.end} className={link} {...warm(i.to)}><i.icon size={20} strokeWidth={1.75} />{i.label}</NavLink>)}
        </nav>
        <div className="mt-auto border-t border-line pt-3 text-sm">
          <div className="px-2 mb-3 flex items-center justify-between"><span className="text-xs text-muted">{t.common.language}</span><LangSwitch /></div>
          <div className="flex items-center gap-2 px-2 mb-2"><span className="h-9 w-9 rounded-full bg-primary-soft text-primary grid place-items-center font-semibold shrink-0">{initial}</span><div className="min-w-0"><p className="font-semibold truncate">{user?.name}</p><p className="text-xs text-muted truncate">{user?.email}</p></div></div>
          <button onClick={out} className="btn btn-ghost w-full"><LogOut size={16} />{t.nav.logout}</button>
        </div>
      </aside>
      <div className="flex-1 min-w-0">
        <header className="no-print md:hidden flex items-center justify-between gap-2 pt-[max(.5rem,env(safe-area-inset-top))] pb-2 pl-[max(1rem,env(safe-area-inset-left))] pr-[max(.5rem,env(safe-area-inset-right))] bg-bg sticky top-0 z-20">
          <div className="flex items-center gap-2 min-w-0"><Logo size={28} /><span className="text-[17px] font-semibold truncate">{titleFor(pathname, items)}</span></div>
          <div className="relative flex items-center gap-2">
            <button onClick={() => setMenu(m => !m)} aria-haspopup="menu" aria-expanded={menu} aria-label={t.nav.account} className="grid place-items-center h-11 w-11 rounded-full">
              <span className="h-8 w-8 rounded-full bg-primary-soft text-primary grid place-items-center text-sm font-semibold">{initial}</span>
            </button>
            {menu && (<>
              <div className="fixed inset-0 z-30" onClick={() => setMenu(false)} />
              <div role="menu" className="absolute right-0 top-full mt-2 z-40 w-64 card p-2 shadow-[0_8px_24px_rgba(17,20,24,.10)]">
                <div className="px-2 py-1.5"><p className="text-sm font-semibold truncate">{user?.name}</p><p className="text-xs text-muted truncate">{user?.email}</p></div>
                <div className="flex items-center justify-between px-2 py-2"><span className="text-sm text-ink-2">{t.common.language}</span><LangSwitch /></div>
                <button role="menuitem" onClick={out} className="w-full flex items-center gap-2 px-2 min-h-11 rounded-lg text-sm text-danger hover:bg-surface-2"><LogOut size={16} />{t.nav.logout}</button>
              </div>
            </>)}
          </div>
        </header>
        <main id="main" tabIndex={-1} className="px-4 pt-2 md:p-8 pb-[calc(6rem+env(safe-area-inset-bottom))] md:pb-8 max-w-[1080px] mx-auto outline-none">
          <Suspense fallback={<RouteSkeleton />}><Outlet /></Suspense>
        </main>
      </div>
      {kind === 'hkd' && (
        <>
          <nav aria-label={t.nav.quick} className="no-print md:hidden fixed bottom-0 inset-x-0 z-30 bg-surface border-t border-line grid grid-cols-5 items-end pb-[env(safe-area-inset-bottom)] pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)]">
            {items.filter(i => i.main).map(i => i.to === '/app/upload' ? (
              <NavLink key={i.to} to={i.to} {...warm(i.to)} aria-label={i.label} className="flex flex-col items-center gap-1 pt-1.5 pb-2 text-xs font-medium text-ink-2">
                <span className="grid place-items-center h-11 w-11 rounded-full bg-primary text-white active:scale-95 transition-transform"><Plus size={24} strokeWidth={2.25} /></span>
              </NavLink>
            ) : (
              <NavLink key={i.to} to={i.to} end={i.end} {...warm(i.to)} className={({ isActive }) => `flex flex-col items-center justify-center gap-1 h-16 px-1 text-xs leading-tight font-medium ${isActive ? 'text-primary' : 'text-ink-3'}`}>
                <i.icon size={22} strokeWidth={1.75} /><span className="truncate max-w-full">{i.short}</span>
              </NavLink>
            ))}
            <button onClick={() => setMore(true)} aria-haspopup="dialog" aria-expanded={more} className={`flex flex-col items-center justify-center gap-1 h-16 px-1 text-xs leading-tight font-medium ${moreActive ? 'text-primary' : 'text-ink-3'}`}>
              <MoreHorizontal size={22} strokeWidth={1.75} /><span className="truncate max-w-full">{t.nav.more}</span>
            </button>
          </nav>
          <div className={`no-print md:hidden fixed inset-0 z-40 transition-opacity duration-200 ${more ? 'opacity-100' : 'opacity-0 pointer-events-none'}`} aria-hidden={!more}>
            <div className="absolute inset-0 bg-ink/40" onClick={() => setMore(false)} />
            <div ref={sheetRef} role="dialog" aria-modal="true" aria-label={t.nav.moreTitle}
              className={`absolute bottom-0 inset-x-0 max-h-[85dvh] overflow-y-auto overscroll-contain bg-surface rounded-t-3xl px-4 pt-2 pb-[calc(1rem+env(safe-area-inset-bottom))] shadow-[0_-8px_32px_rgba(17,20,24,.12)] transition-transform duration-[240ms] ease-[cubic-bezier(.2,.8,.2,1)] ${more ? 'translate-y-0' : 'translate-y-full'}`}>
              <button onClick={() => setMore(false)} aria-label={t.nav.more} className="block mx-auto mb-2 h-6 w-16"><span className="block mx-auto h-1.5 w-10 rounded-full bg-line" /></button>
              <p className="px-1 pb-2 text-[17px] font-semibold">{t.nav.moreTitle}</p>
              <div className="rounded-2xl bg-surface-2/60 divide-y divide-line overflow-hidden">
                {extra.map(i => (
                  <NavLink key={i.to} to={i.to} tabIndex={more ? 0 : -1} {...warm(i.to)} className={({ isActive }) => `flex items-center gap-3 min-h-14 px-4 text-[15px] ${isActive ? 'text-primary font-semibold' : 'text-ink'}`}>
                    <Icon3D name={i.i3} size={32} />
                    <span className="flex-1 truncate">{i.label}</span><ChevronRight size={18} className="text-ink-3" />
                  </NavLink>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
