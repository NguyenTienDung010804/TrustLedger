import { Component, createContext, useCallback, useContext, useEffect, useRef, useState, type ButtonHTMLAttributes, type ErrorInfo, type ReactNode } from 'react'
import { AlertTriangle, CheckCircle2, Info, Lock, RefreshCw, X } from 'lucide-react'
import { Link } from 'react-router-dom'
import { api, ApiError, num1 } from '../api'
import { useT } from '../i18n'
import { getDict } from '../i18n/store'

export const Skeleton = ({ className = 'h-24' }: { className?: string }) => <div className={`skeleton ${className}`} aria-hidden />

/* ---------- data fetching with cache, abort, background revalidation ---------- */
// In-memory cache mirrored to sessionStorage so a reload or revisit renders instantly (stale-while-revalidate)
const SS = 'tl_swr:'
const cache = {
  m: new Map<string, unknown>(),
  has(k: string) { return this.get(k) !== undefined },
  get(k: string) {
    if (this.m.has(k)) return this.m.get(k)
    try { const r = sessionStorage.getItem(SS + k); if (r != null) { const v = JSON.parse(r); this.m.set(k, v); return v } } catch { /* ignore */ }
    return undefined
  },
  set(k: string, v: unknown) {
    this.m.set(k, v)
    try { const j = JSON.stringify(v); if (j.length < 400_000) sessionStorage.setItem(SS + k, j) } catch { /* quota */ }
  },
  delete(k: string) { this.m.delete(k); try { sessionStorage.removeItem(SS + k) } catch { /* ignore */ } },
  keys() { const ks = new Set(this.m.keys()); try { for (let i = 0; i < sessionStorage.length; i++) { const k = sessionStorage.key(i); if (k?.startsWith(SS)) ks.add(k.slice(SS.length)) } } catch { /* ignore */ } return ks },
  clear() { for (const k of this.keys()) this.delete(k); if ('caches' in window) caches.delete('tl-api').catch(() => {}) },
}
const inflight = new Map<string, Promise<unknown>>()

export function prefetch(path: string) {
  if (cache.has(path) || inflight.has(path)) return
  const p = api(path).then(d => { cache.set(path, d); return d }).catch(() => undefined).finally(() => inflight.delete(path))
  inflight.set(path, p)
}
export function getOrFetch<T>(path: string): Promise<T> {
  if (cache.has(path)) return Promise.resolve(cache.get(path) as T)
  prefetch(path)
  return (inflight.get(path) as Promise<T | undefined>).then(d => d === undefined ? api<T>(path).then(x => { cache.set(path, x); return x }) : d)
}
export const peekCache = (path: string) => cache.get(path)
export const invalidate = (prefix = '') => { for (const k of [...cache.keys()]) if (k.startsWith(prefix)) cache.delete(k) }
export const clearCache = () => cache.clear()

export function useFetch<T>(path: string | null) {
  const [data, setDataState] = useState<T | null>(() => (path ? (cache.get(path) as T) ?? null : null))
  const [error, setError] = useState<ApiError | null>(null)
  const [loading, setLoading] = useState(() => !!path && !cache.has(path))
  const [tick, setTick] = useState(0)
  const pathRef = useRef(path)
  pathRef.current = path

  useEffect(() => {
    if (!path) { setLoading(false); return }
    const ctrl = new AbortController()
    const cached = cache.get(path) as T | undefined
    if (cached !== undefined) setDataState(cached) // otherwise keep previous data (keepPreviousData)
    setLoading(cached === undefined); setError(null)
    const pending = inflight.get(path) as Promise<T | undefined> | undefined
    ;(pending ? pending.then(d => d === undefined ? api<T>(path, { signal: ctrl.signal }) : d) : api<T>(path, { signal: ctrl.signal }))
      .then(d => { cache.set(path, d); if (!ctrl.signal.aborted) setDataState(d) })
      .catch(e => { if (ctrl.signal.aborted || (e as Error)?.name === 'AbortError') return; setError(e instanceof ApiError ? e : new ApiError(0, String(e))) })
      .finally(() => { if (!ctrl.signal.aborted) setLoading(false) })
    return () => ctrl.abort()
  }, [path, tick])

  const reload = useCallback(() => setTick(t => t + 1), [])
  const setData = useCallback((u: T | null | ((d: T | null) => T | null)) => {
    setDataState(prev => {
      const next = typeof u === 'function' ? (u as (d: T | null) => T | null)(prev) : u
      if (pathRef.current) { if (next == null) cache.delete(pathRef.current); else cache.set(pathRef.current, next) }
      return next
    })
  }, [])
  return { data, error, loading, reload, setData }
}

/* ---------- layout primitives ---------- */
export const Card = ({ children, className = '' }: { children: ReactNode; className?: string }) => <div className={`card p-4 md:p-5 ${className}`}>{children}</div>

export const PageTitle = ({ title, sub, right }: { title: string; sub?: string; right?: ReactNode }) => {
  useEffect(() => { document.title = `${title} · TrustLedger` }, [title])
  return (
    <div className="flex flex-wrap items-start justify-between gap-3 mb-5">
      <div><h1 className="text-2xl md:text-3xl font-semibold tracking-tight text-deep">{title}</h1>{sub && <p className="text-sm text-muted mt-1">{sub}</p>}</div>
      {right}
    </div>
  )
}

export const RouteSkeleton = () => (
  <div className="space-y-4" aria-busy="true" aria-label={getDict()?.common.loading}>
    <Skeleton className="h-9 w-56" />
    <Skeleton className="h-32" />
    <Skeleton className="h-64" />
  </div>
)

export const ErrorBox = ({ error, onRetry }: { error: ApiError; onRetry?: () => void }) => (
  <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 flex items-center gap-3">
    <AlertTriangle size={18} /> <span className="flex-1">{error.message}</span>
    {onRetry && <button className="btn btn-ghost !py-1" onClick={onRetry}>{getDict().common.retry}</button>}
  </div>
)

export const Locked = ({ msg }: { msg: string }) => (
  <Card className="text-center py-12"><Lock className="mx-auto text-slate-400 mb-3" size={40} /><p className="font-semibold text-slate-700">{getDict().common.locked}</p><p className="text-sm text-muted mt-1">{msg}</p></Card>
)

const gradeColor: Record<string, string> = { A: 'bg-emerald-600', B: 'bg-lime-600', C: 'bg-amber-600', D: 'bg-orange-600', E: 'bg-red-600' }
export const Grade = ({ g, size = 'h-10 w-10 text-lg' }: { g?: string; size?: string }) => <span aria-label={getDict().common.grade(g ?? '-')} className={`inline-flex items-center justify-center rounded-xl text-white font-bold ${size} ${gradeColor[g ?? ''] ?? 'bg-slate-500'}`}>{g ?? '-'}</span>

export function Page<T>({ f, children, skel }: { f: ReturnType<typeof useFetch<T>>; children: (d: T) => ReactNode; skel?: ReactNode }) {
  if (f.error && !f.data) return <ErrorBox error={f.error} onRetry={f.reload} />
  if (!f.data) return <>{skel ?? <div className="space-y-3"><Skeleton className="h-28" /><Skeleton className="h-64" /></div>}</>
  return <>{children(f.data)}</>
}

/* ---------- design primitives ---------- */
export type Tone = 'neutral' | 'primary' | 'success' | 'danger' | 'warning'
const toneCls: Record<Tone, string> = {
  neutral: 'bg-slate-100 text-slate-700', primary: 'bg-blue-50 text-primary', success: 'bg-emerald-50 text-emerald-700',
  danger: 'bg-rose-50 text-rose-700', warning: 'bg-amber-50 text-amber-800',
}
export const Badge = ({ tone = 'neutral', children, className = '' }: { tone?: Tone; children: ReactNode; className?: string }) =>
  <span className={`inline-flex items-center gap-1 text-xs font-medium px-2 py-0.5 rounded-full ${toneCls[tone]} ${className}`}>{children}</span>

export function Stat({ label, value, sub, icon, tone = 'primary', delta }: { label: string; value: ReactNode; sub?: ReactNode; icon?: ReactNode; tone?: Tone; delta?: number | null }) {
  return (
    <div className="card p-4">
      <div className="flex items-center justify-between gap-2">
        <span className="label">{label}</span>
        {icon && <span className={`h-8 w-8 rounded-lg grid place-items-center ${toneCls[tone]}`}>{icon}</span>}
      </div>
      <p className="mt-2 text-lg md:text-xl font-semibold tabular-nums text-slate-900 truncate">{value}</p>
      <div className="mt-1 flex items-center gap-2 text-xs text-muted min-h-4">
        {delta != null && isFinite(delta) && <Badge tone={delta >= 0 ? 'success' : 'danger'}>{delta >= 0 ? '▲' : '▼'} {num1(Math.abs(delta))}%</Badge>}
        {sub}
      </div>
    </div>
  )
}

export function Segmented<V extends string | number>({ value, options, onChange, label }: { value: V; options: { v: V; l: string }[]; onChange: (v: V) => void; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="inline-flex rounded-xl bg-slate-100 p-1 no-print">
      {options.map(o => (
        <button key={String(o.v)} role="tab" aria-selected={value === o.v} onClick={() => onChange(o.v)}
          className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${value === o.v ? 'bg-white text-deep shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}>{o.l}</button>
      ))}
    </div>
  )
}

export function EmptyState({ icon, title, hint, to, cta }: { icon?: ReactNode; title: string; hint?: string; to?: string; cta?: string }) {
  return (
    <div className="text-center py-10 px-4">
      {icon && <div className="mx-auto mb-3 h-16 w-16 grid place-items-center">{icon}</div>}
      <p className="font-semibold text-slate-800">{title}</p>
      {hint && <p className="text-sm text-muted mt-1 max-w-sm mx-auto">{hint}</p>}
      {to && cta && <Link to={to} className="btn btn-primary mt-4">{cta}</Link>}
    </div>
  )
}

type Variant = 'primary' | 'ghost' | 'danger'
export const Button = ({ variant = 'primary', loading, children, className = '', ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; loading?: boolean }) => (
  <button {...p} disabled={p.disabled || loading} className={`btn btn-${variant} ${className}`}>{loading && <Spinner />}{children}</button>
)
export const Spinner = ({ className = 'h-4 w-4' }: { className?: string }) => <span aria-hidden className={`inline-block animate-spin rounded-full border-2 border-current border-r-transparent ${className}`} />

/* ---------- toast ---------- */
type ToastT = { id: number; ok: boolean; text: string }
const ToastCtx = createContext<(text: string, ok?: boolean) => void>(() => {})
export const useToast = () => useContext(ToastCtx)
export function ToastProvider({ children }: { children: ReactNode }) {
  const t = useT()
  const [items, setItems] = useState<ToastT[]>([])
  const push = useCallback((text: string, ok = true) => {
    const id = Date.now() + Math.random()
    setItems(s => [...s.slice(-2), { id, ok, text }])
    setTimeout(() => setItems(s => s.filter(t => t.id !== id)), 4000)
  }, [])
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div aria-live="polite" className="fixed z-50 left-1/2 -translate-x-1/2 bottom-24 md:bottom-6 flex flex-col gap-2 w-[min(92vw,420px)] pointer-events-none">
        {items.map(it => (
          <div key={it.id} role={it.ok ? 'status' : 'alert'} className="toast pointer-events-auto flex items-start gap-2 rounded-xl bg-slate-900 text-white text-sm px-4 py-3 shadow-sm">
            {it.ok ? <CheckCircle2 size={18} className="text-emerald-400 shrink-0" /> : <AlertTriangle size={18} className="text-amber-400 shrink-0" />}
            <span className="flex-1">{it.text}</span>
            <button aria-label={t.common.close} className="rounded p-0.5 hover:bg-white/10" onClick={() => setItems(s => s.filter(x => x.id !== it.id))}><X size={16} /></button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  )
}

/* ---------- error boundary (handles stale chunks after deploy) ---------- */
export class ErrorBoundary extends Component<{ children: ReactNode }, { err: Error | null }> {
  state = { err: null as Error | null }
  static getDerivedStateFromError(err: Error) { return { err } }
  componentDidCatch(err: Error, _info: ErrorInfo) {
    if (/dynamically imported module|Importing a module script failed|Failed to fetch/i.test(err.message) && !sessionStorage.getItem('tl_chunk_reload')) {
      sessionStorage.setItem('tl_chunk_reload', '1'); location.reload()
    }
  }
  render() {
    if (!this.state.err) return this.props.children
    return (
      <div className="min-h-[50vh] grid place-items-center p-6">
        <div className="card p-6 text-center max-w-sm">
          <AlertTriangle className="mx-auto text-amber-600 mb-2" size={32} />
          <p className="font-semibold">{getDict()?.common.error ?? 'Error'}</p><p className="text-sm text-muted mt-1">{getDict()?.common.reloadHint}</p>
          <button className="btn btn-primary mt-4" onClick={() => { sessionStorage.removeItem('tl_chunk_reload'); location.reload() }}><RefreshCw size={16} />{getDict()?.common.reload ?? 'Reload'}</button>
        </div>
      </div>
    )
  }
}

/* ---------- info tooltip (hover + keyboard focus + tap) ---------- */
export function Hint({ text, label }: { text: string; label: string }) {
  const [open, setOpen] = useState(false)
  const id = useRef(`h${Math.random().toString(36).slice(2, 8)}`).current
  return (
    <span className="relative inline-flex group" onMouseLeave={() => setOpen(false)}>
      <button type="button" aria-label={label} aria-describedby={id} onClick={() => setOpen(o => !o)} onBlur={() => setOpen(false)}
        className="text-slate-400 hover:text-primary rounded-full p-0.5 -m-0.5"><Info size={14} /></button>
      <span role="tooltip" id={id}
        className={`absolute z-30 bottom-full left-1/2 -translate-x-1/2 mb-2 w-64 max-w-[70vw] rounded-xl bg-slate-900 text-white text-xs font-normal normal-case tracking-normal leading-relaxed px-3 py-2 shadow-sm transition-opacity duration-150 pointer-events-none ${open ? 'opacity-100' : 'opacity-0 group-hover:opacity-100 group-focus-within:opacity-100'}`}>{text}</span>
    </span>
  )
}

const tierCls: Record<string, string> = {
  A: 'bg-emerald-600 text-white', B: 'bg-sky-600 text-white', C: 'bg-amber-500 text-white', D: 'bg-slate-400 text-white',
}
export const TierChip = ({ tier, title }: { tier?: string; title?: string }) =>
  <span title={title} className={`inline-grid place-items-center h-6 min-w-6 px-1.5 rounded-md text-xs font-bold ${tierCls[(tier ?? '').charAt(0)] ?? 'bg-slate-300 text-white'}`}>{tier ?? '?'}</span>
