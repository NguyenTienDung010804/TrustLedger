import { createContext, useContext, useState, type ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router-dom'
import { clearCache, prefetch } from './components/ui'
import { getLang } from './i18n/store'
import { preload } from './routes'
import { api, clearSession, getStoredUser, getToken, setSession, type User } from './api'

interface Ctx { user: User | null; login: (e: string, p: string) => Promise<User>; register: (b: Record<string, unknown>) => Promise<User>; logout: () => void }
const AuthCtx = createContext<Ctx>(null as unknown as Ctx)
export const useAuth = () => useContext(AuthCtx)
export const homeFor = (u: User) => (u.role === 'bank' ? '/bank' : '/app')

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(getToken() ? getStoredUser() : null)
  const done = (r: { access_token: string; user: User }) => {
    clearCache(); setSession(r.access_token, r.user)
    // Fire the home page data + chunk in parallel before the route even mounts
    if (r.user.role === 'bank') { preload('/bank'); prefetch(`/bank/profiles?lang=${getLang()}`) } else { preload('/app'); prefetch('/dashboard'); prefetch(`/passport/summary?lang=${getLang()}`) }
    setUser(r.user); return r.user
  }
  return (
    <AuthCtx.Provider value={{
      user,
      login: async (email, password) => done(await api('/auth/login', { body: { email, password } })),
      register: async (b) => done(await api('/auth/register', { body: b })),
      logout: () => { clearSession(); setUser(null) },
    }}>{children}</AuthCtx.Provider>
  )
}

export function Guard({ role, children }: { role: 'hkd' | 'bank'; children: ReactNode }) {
  const { user } = useAuth()
  const loc = useLocation()
  if (!user) return <Navigate to={`/login?next=${encodeURIComponent(loc.pathname + loc.search)}`} replace />
  if (user.role !== role) return <Navigate to={homeFor(user)} replace />
  return <>{children}</>
}
