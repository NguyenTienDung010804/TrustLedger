import { lazy, Suspense, useEffect } from 'react'
import { Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Guard, useAuth } from './auth'
import Landing from './pages/Landing'
import { Login, Register } from './pages/AuthPages'
import { ErrorBoundary, RouteSkeleton, clearCache } from './components/ui'
import { loaders } from './routes'

const Layout = lazy(() => import('./components/Layout'))
const Dashboard = lazy(loaders['/app'])
const Upload = lazy(loaders['/app/upload'])
const Transactions = lazy(loaders['/app/transactions'])
const Forecast = lazy(loaders['/app/forecast'])
const Health = lazy(loaders['/app/health'])
const Trust = lazy(loaders['/app/trust'])
const Passport = lazy(loaders['/app/passport'])
const Books = lazy(loaders['/app/books'])
const Consent = lazy(loaders['/app/consent'])
const Assistant = lazy(loaders['/app/assistant'])
const Agents = lazy(loaders['/app/agents'])
const BankHome = lazy(() => loaders['/bank']().then(m => ({ default: m.BankHome })))
const Pricing = lazy(() => import('./pages/Pricing'))
const Investors = lazy(() => import('./pages/Investors'))
const Verify = lazy(() => import('./pages/Verify'))
const NotFound = lazy(() => import('./pages/NotFound'))
const BankDetail = lazy(() => loaders['/bank']().then(m => ({ default: m.BankDetail })))

function SessionWatcher() {
  const nav = useNavigate(); const loc = useLocation(); const { logout } = useAuth()
  useEffect(() => {
    const h = () => {
      logout(); clearCache()
      if (loc.pathname !== '/login') nav(`/login?next=${encodeURIComponent(loc.pathname + loc.search)}`, { replace: true })
    }
    window.addEventListener('tl:unauthorized', h)
    return () => window.removeEventListener('tl:unauthorized', h)
  }, [nav, loc, logout])
  useEffect(() => { sessionStorage.removeItem('tl_chunk_reload') }, [loc.pathname])
  return null
}

const Full = () => <div className="p-6 max-w-6xl mx-auto"><RouteSkeleton /></div>

export default function App() {
  return (
    <ErrorBoundary>
      <SessionWatcher />
      <Suspense fallback={<Full />}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/pricing" element={<Pricing />} />
          <Route path="/investors" element={<Investors />} />
          <Route path="/verify/:id" element={<Verify />} />
          <Route path="/app" element={<Guard role="hkd"><Layout kind="hkd" /></Guard>}>
            <Route index element={<Dashboard />} />
            <Route path="upload" element={<Upload />} />
            <Route path="transactions" element={<Transactions />} />
            <Route path="forecast" element={<Forecast />} />
            <Route path="health" element={<Health />} />
            <Route path="trust" element={<Trust />} />
            <Route path="passport" element={<Passport />} />
            <Route path="books" element={<Books />} />
            <Route path="consent" element={<Consent />} />
            <Route path="assistant" element={<Assistant />} />
            <Route path="agents" element={<Agents />} />
          </Route>
          <Route path="/bank" element={<Guard role="bank"><Layout kind="bank" /></Guard>}>
            <Route index element={<BankHome />} />
            <Route path=":id" element={<BankDetail />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </Suspense>
    </ErrorBoundary>
  )
}
