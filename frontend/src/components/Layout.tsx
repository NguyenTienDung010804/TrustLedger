import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { LayoutDashboard, Upload, Receipt, TrendingUp, HeartPulse, ShieldCheck, BadgeCheck, BookOpen, KeyRound, Bot, LogOut, Landmark, MoreHorizontal, ChevronDown } from 'lucide-react'
import { Suspense, useEffect, useRef, useState } from 'react'
import Logo from './Logo'
import { useAuth } from '../auth'
import { RouteSkeleton, clearCache } from './ui'
import { preload } from '../routes'
import { LangSwitch, useT } from '../i18n'
import type { Dict } from '../i18n/vi'

type Item = { to: string; label: string; short: string; icon: typeof Bot; end?: boolean; main?: boolean }
type N = Dict['nav']
const hkd = (n: N): Item[] => [
  { to: '/app', label: n.dashboard, short: n.dashboard, icon: LayoutDashboard, end: true, main: true },
  { to: '/app/upload', label: n.upload, short: n.upload, icon: Upload, main: true },
  { to: '/app/transactions', label: n.transactions, short: n.transactions, icon: Receipt, main: true },
  { to: '/app/passport', label: n.passport, short: n.passportShort, icon: BadgeCheck, main: true },
  { to: '/app/forecast', label: n.forecast, short: n.forecast, icon: TrendingUp },
  { to: '/app/health', label: n.health, short: n.health, icon: HeartPulse },
  { to: '/app/trust', label: n.trust, short: n.trust, icon: ShieldCheck },
  { to: '/app/books', label: n.books, short: n.books, icon: BookOpen },
  { to: '/app/consent', label: n.consent, short: n.consentShort, icon: KeyRound },
  { to: '/app/agents', label: n.agents, short: n.agents, icon: Bot },
  { to: '/app/assistant', label: n.assistant, short: n.assistantShort, icon: Bot },
]
const bank = (n: N): Item[] => [{ to: '/bank', label: n.bankProfiles, short: n.bankShort, icon: Landmark, end: true }]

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
    if (more) sheetRef.current?.querySelector<HTMLElement>('a')?.focus()
    return () => window.removeEventListener('keydown', k)
  }, [more, menu])

  const link = ({ isActive }: { isActive: boolean }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-colors ${isActive ? 'bg-blue-50 text-primary' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'}`
  const initial = (user?.name || user?.email || '?').trim().charAt(0).toUpperCase()

  return (
    <div className="min-h-screen md:flex">
      <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-50 btn btn-primary">{t.common.skip}</a>
      <aside className="no-print hidden md:flex w-64 shrink-0 flex-col gap-1 p-4 bg-white border-r border-slate-200 sticky top-0 h-screen">
        <div className="mb-5 px-2 flex items-center justify-between gap-2"><Logo text /></div>
        <nav aria-label={t.nav.main} className="flex flex-col gap-1">
          {items.map(i => <NavLink key={i.to} to={i.to} end={i.end} className={link} {...warm(i.to)}><i.icon size={18} />{i.label}</NavLink>)}
        </nav>
        <div className="mt-auto border-t border-slate-200 pt-3 text-sm">
          <div className="px-2 mb-3 flex items-center justify-between"><span className="text-xs text-muted">{t.common.language}</span><LangSwitch /></div>
          <div className="flex items-center gap-2 px-2 mb-2"><span className="h-9 w-9 rounded-full bg-gradient-to-br from-primary to-accent text-white grid place-items-center font-semibold shrink-0">{initial}</span><div className="min-w-0"><p className="font-semibold truncate">{user?.name}</p><p className="text-xs text-muted truncate">{user?.email}</p></div></div>
          <button onClick={out} className="btn btn-ghost w-full"><LogOut size={16} />{t.nav.logout}</button>
        </div>
      </aside>
      <div className="flex-1 min-w-0">
        <header className="no-print md:hidden flex items-center justify-between gap-2 px-4 py-3 bg-white/85 backdrop-blur sticky top-0 z-20 border-b border-slate-200">
          <div className="flex items-center gap-2 min-w-0"><Logo size={26} /><span className="font-semibold text-deep truncate">{titleFor(pathname, items)}</span></div>
          <div className="relative flex items-center gap-2">
            <LangSwitch />
            <button onClick={() => setMenu(m => !m)} aria-haspopup="menu" aria-expanded={menu} aria-label={t.nav.account} className="flex items-center gap-1 p-1 rounded-full">
              <span className="h-8 w-8 rounded-full bg-gradient-to-br from-primary to-accent text-white grid place-items-center text-sm font-semibold">{initial}</span><ChevronDown size={14} className="text-slate-500" />
            </button>
            {menu && (<>
              <div className="fixed inset-0 z-30" onClick={() => setMenu(false)} />
              <div role="menu" className="absolute right-0 top-full mt-2 z-40 w-60 card p-2 shadow-lg">
                <div className="px-2 py-1.5"><p className="text-sm font-semibold truncate">{user?.name}</p><p className="text-xs text-muted truncate">{user?.email}</p></div>
                <button role="menuitem" onClick={out} className="w-full flex items-center gap-2 px-2 py-2 rounded-lg text-sm text-rose-700 hover:bg-rose-50"><LogOut size={16} />{t.nav.logout}</button>
              </div>
            </>)}
          </div>
        </header>
        <main id="main" tabIndex={-1} className="p-4 md:p-8 pb-28 md:pb-8 max-w-6xl mx-auto outline-none">
          <Suspense fallback={<RouteSkeleton />}><Outlet /></Suspense>
        </main>
      </div>
      {kind === 'hkd' && (
        <>
          <nav aria-label={t.nav.quick} className="no-print md:hidden fixed bottom-0 inset-x-0 z-30 bg-white/90 backdrop-blur border-t border-slate-200 grid grid-cols-5 pb-[env(safe-area-inset-bottom)]">
            {items.filter(i => i.main).map(i => (
              <NavLink key={i.to} to={i.to} end={i.end} {...warm(i.to)} className={({ isActive }) => `flex flex-col items-center gap-0.5 pt-2 pb-1.5 text-[11px] font-medium ${isActive ? 'text-primary' : 'text-slate-600'}`}>
                {({ isActive }) => <><span className={`px-4 py-1 rounded-full transition-colors ${isActive ? 'bg-primary/10' : ''}`}><i.icon size={20} /></span>{i.short}</>}
              </NavLink>
            ))}
            <button onClick={() => setMore(true)} aria-haspopup="dialog" aria-expanded={more} className={`flex flex-col items-center gap-0.5 pt-2 pb-1.5 text-[11px] font-medium ${moreActive ? 'text-primary' : 'text-slate-600'}`}>
              <span className={`px-4 py-1 rounded-full ${moreActive ? 'bg-primary/10' : ''}`}><MoreHorizontal size={20} /></span>{t.nav.more}
            </button>
          </nav>
          <div className={`no-print md:hidden fixed inset-0 z-40 transition-opacity ${more ? 'opacity-100' : 'opacity-0 pointer-events-none'}`} aria-hidden={!more}>
            <div className="absolute inset-0 bg-slate-900/40" onClick={() => setMore(false)} />
            <div ref={sheetRef} role="dialog" aria-modal="true" aria-label={t.nav.moreTitle}
              className={`absolute bottom-0 inset-x-0 bg-white rounded-t-3xl px-4 pt-2 pb-[calc(1rem+env(safe-area-inset-bottom))] transition-transform duration-200 ${more ? 'translate-y-0' : 'translate-y-full'}`}>
              <div className="mx-auto mb-3 h-1.5 w-10 rounded-full bg-slate-300" />
              <div className="grid grid-cols-3 gap-3">
                {extra.map(i => (
                  <NavLink key={i.to} to={i.to} tabIndex={more ? 0 : -1} {...warm(i.to)} className={({ isActive }) => `flex flex-col items-center gap-1 p-3 rounded-2xl text-xs text-center ${isActive ? 'bg-blue-50 text-primary font-semibold' : 'bg-slate-50 text-slate-700'}`}><i.icon size={22} className="text-primary" />{i.label}</NavLink>
                ))}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
