import { useEffect, useState, useCallback, type ReactNode } from 'react'
import { AlertTriangle, Lock } from 'lucide-react'
import { api, ApiError } from '../api'

export const Skeleton = ({ className = 'h-24' }: { className?: string }) => <div className={`skeleton ${className}`} />

export function useFetch<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<ApiError | null>(null)
  const [loading, setLoading] = useState(!!path)
  const load = useCallback(() => {
    if (!path) return
    setLoading(true); setError(null)
    api<T>(path).then(setData).catch(e => setError(e instanceof ApiError ? e : new ApiError(0, String(e)))).finally(() => setLoading(false))
  }, [path])
  useEffect(() => { load() }, [load])
  return { data, error, loading, reload: load, setData }
}

export const Card = ({ children, className = '' }: { children: ReactNode; className?: string }) => <div className={`glass rounded-2xl p-4 md:p-5 ${className}`}>{children}</div>

export const PageTitle = ({ title, sub, right }: { title: string; sub?: string; right?: ReactNode }) => (
  <div className="flex items-start justify-between gap-3 mb-4">
    <div><h1 className="text-xl md:text-2xl font-bold text-deep">{title}</h1>{sub && <p className="text-sm text-slate-500">{sub}</p>}</div>
    {right}
  </div>
)

export const ErrorBox = ({ error, onRetry }: { error: ApiError; onRetry?: () => void }) => (
  <div className="rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700 flex items-center gap-3">
    <AlertTriangle size={18} /> <span className="flex-1">{error.message}</span>
    {onRetry && <button className="btn btn-ghost !py-1" onClick={onRetry}>Thử lại</button>}
  </div>
)

export const Locked = ({ msg }: { msg: string }) => (
  <Card className="text-center py-12"><Lock className="mx-auto text-slate-400 mb-3" size={40} /><p className="font-semibold text-slate-700">Hồ sơ đã khóa</p><p className="text-sm text-slate-500 mt-1">{msg}</p></Card>
)

const gradeColor: Record<string, string> = { A: 'bg-emerald-500', B: 'bg-lime-500', C: 'bg-amber-500', D: 'bg-orange-500', E: 'bg-red-500' }
export const Grade = ({ g, size = 'h-10 w-10 text-lg' }: { g?: string; size?: string }) => <span className={`inline-flex items-center justify-center rounded-xl text-white font-bold ${size} ${gradeColor[g ?? ''] ?? 'bg-slate-400'}`}>{g ?? '-'}</span>

export function Page<T>({ f, children, skel }: { f: ReturnType<typeof useFetch<T>>; children: (d: T) => ReactNode; skel?: ReactNode }) {
  if (f.error) return <ErrorBox error={f.error} onRetry={f.reload} />
  if (!f.data) return <>{skel ?? <div className="space-y-3"><Skeleton className="h-28" /><Skeleton className="h-64" /></div>}</>
  return <>{children(f.data)}</>
}
