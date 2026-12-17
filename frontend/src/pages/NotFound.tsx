import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useMeta } from '../meta'
import { LangSwitch, useT } from '../i18n'
import { useAuth } from '../auth'
import Logo from '../components/Logo'

export default function NotFound() {
  const t = useT().notFound
  const { user } = useAuth()
  useMeta(t.docTitle)
  useEffect(() => {
    const m = document.createElement('meta')
    m.name = 'robots'; m.content = 'noindex'
    document.head.appendChild(m)
    return () => m.remove()
  }, [])
  return (
    <div className="min-h-[100dvh] flex flex-col bg-slate-50">
      <header className="flex items-center justify-between px-4 md:px-6 h-16">
        <Link to="/" aria-label="TrustLedger"><Logo size={32} text /></Link>
        <LangSwitch />
      </header>
      <main id="main" className="flex-1 grid place-items-center px-4">
        <div className="text-center max-w-md">
          <p className="text-6xl font-bold text-primary tabular-nums" aria-hidden="true">404</p>
          <h1 className="mt-4 text-2xl font-semibold text-slate-900">{t.title}</h1>
          <p className="mt-2 text-slate-600">{t.body}</p>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/" className="btn btn-ghost">{t.home}</Link>
            {user && <Link to={user.role === 'bank' ? '/bank' : '/app'} className="btn btn-primary">{t.app}</Link>}
          </div>
        </div>
      </main>
    </div>
  )
}
