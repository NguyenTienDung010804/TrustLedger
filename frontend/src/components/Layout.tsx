import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { LayoutDashboard, Upload, Receipt, TrendingUp, HeartPulse, ShieldCheck, BadgeCheck, BookOpen, KeyRound, Bot, LogOut, Landmark, MoreHorizontal } from 'lucide-react'
import { useState } from 'react'
import Logo from './Logo'
import { useAuth } from '../auth'

type Item = { to: string; label: string; icon: typeof Bot; end?: boolean; main?: boolean }
const hkd: Item[] = [
  { to: '/app', label: 'Tổng quan', icon: LayoutDashboard, end: true, main: true },
  { to: '/app/upload', label: 'Nhập liệu', icon: Upload, main: true },
  { to: '/app/transactions', label: 'Giao dịch', icon: Receipt, main: true },
  { to: '/app/forecast', label: 'Dự báo', icon: TrendingUp },
  { to: '/app/health', label: 'Sức khỏe', icon: HeartPulse },
  { to: '/app/trust', label: 'Tin cậy', icon: ShieldCheck },
  { to: '/app/passport', label: 'Hộ chiếu tín dụng', icon: BadgeCheck, main: true },
  { to: '/app/books', label: 'Sổ sách', icon: BookOpen },
  { to: '/app/consent', label: 'Chia sẻ ngân hàng', icon: KeyRound },
  { to: '/app/assistant', label: 'Trợ lý AI', icon: Bot, main: true },
]
const bank: Item[] = [{ to: '/bank', label: 'Hồ sơ khách hàng', icon: Landmark, end: true }]

export default function Layout({ kind }: { kind: 'hkd' | 'bank' }) {
  const { user, logout } = useAuth()
  const nav = useNavigate()
  const [more, setMore] = useState(false)
  const items = kind === 'hkd' ? hkd : bank
  const out = () => { logout(); nav('/login') }
  const link = ({ isActive }: { isActive: boolean }) => `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition ${isActive ? 'bg-primary text-white shadow-md' : 'text-slate-600 hover:bg-blue-50'}`
  return (
    <div className="min-h-screen md:flex">
      <aside className="no-print hidden md:flex w-64 shrink-0 flex-col gap-1 p-4 bg-white/80 border-r border-slate-200 sticky top-0 h-screen">
        <div className="mb-5 px-2"><Logo text /></div>
        {items.map(i => <NavLink key={i.to} to={i.to} end={i.end} className={link}><i.icon size={18} />{i.label}</NavLink>)}
        <div className="mt-auto border-t pt-3 text-sm">
          <p className="px-2 font-semibold truncate">{user?.name}</p><p className="px-2 text-xs text-slate-500 truncate mb-2">{user?.email}</p>
          <button onClick={out} className="btn btn-ghost w-full"><LogOut size={16} />Đăng xuất</button>
        </div>
      </aside>
      <div className="flex-1 min-w-0">
        <header className="no-print md:hidden flex items-center justify-between px-4 py-3 bg-white/80 backdrop-blur sticky top-0 z-20 border-b">
          <Logo size={30} text />
          <button onClick={out} aria-label="Đăng xuất" className="p-2 text-slate-500"><LogOut size={18} /></button>
        </header>
        <main className="p-4 md:p-8 pb-24 md:pb-8 max-w-6xl mx-auto"><Outlet /></main>
      </div>
      {kind === 'hkd' && (
        <>
          <nav className="no-print md:hidden fixed bottom-0 inset-x-0 z-30 bg-white/95 backdrop-blur border-t flex justify-around pb-[env(safe-area-inset-bottom)]">
            {items.filter(i => i.main).map(i => (
              <NavLink key={i.to} to={i.to} end={i.end} className={({ isActive }) => `flex flex-col items-center gap-0.5 py-2 px-2 text-[10px] font-medium ${isActive ? 'text-primary' : 'text-slate-500'}`}><i.icon size={20} />{i.label.split(' ')[0]}</NavLink>
            ))}
            <button onClick={() => setMore(true)} className="flex flex-col items-center gap-0.5 py-2 px-2 text-[10px] font-medium text-slate-500"><MoreHorizontal size={20} />Thêm</button>
          </nav>
          {more && (
            <div className="no-print md:hidden fixed inset-0 z-40 bg-black/40" onClick={() => setMore(false)}>
              <div className="absolute bottom-0 inset-x-0 bg-white rounded-t-3xl p-4 grid grid-cols-3 gap-3" onClick={() => setMore(false)}>
                {items.filter(i => !i.main).map(i => (
                  <NavLink key={i.to} to={i.to} className="flex flex-col items-center gap-1 p-3 rounded-2xl bg-slate-50 text-xs text-center text-slate-700"><i.icon size={22} className="text-primary" />{i.label}</NavLink>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
