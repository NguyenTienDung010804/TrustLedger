export const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000/api/v1'

export interface User { id: number | string; email: string; role: 'hkd' | 'bank'; name: string; business_id?: number | string; bank_id?: number | string }
export interface Tx { id: number | string; date: string; amount: number; direction: 'in' | 'out'; description: string; counterparty?: string; category?: string; category_by?: string; is_anomaly?: boolean; source_kind?: string }

export class ApiError extends Error {
  status: number
  constructor(status: number, msg: string) { super(msg); this.status = status }
}

export const getToken = () => localStorage.getItem('tl_token')
export const setSession = (token: string, user: User) => { localStorage.setItem('tl_token', token); localStorage.setItem('tl_user', JSON.stringify(user)) }
export const clearSession = () => { localStorage.removeItem('tl_token'); localStorage.removeItem('tl_user') }
export const getStoredUser = (): User | null => { try { return JSON.parse(localStorage.getItem('tl_user') || 'null') } catch { return null } }

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const t = getToken()
  if (t) headers.Authorization = `Bearer ${t}`
  let body: BodyInit | undefined
  if (opts.form) body = opts.form
  else if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body) }
  let res: Response
  try { res = await fetch(API + path, { method: opts.method ?? (body ? 'POST' : 'GET'), headers, body, signal: opts.signal }) }
  catch (e) { if ((e as Error)?.name === 'AbortError') throw e; throw new ApiError(0, 'Không kết nối được máy chủ') }
  if (res.status === 401 && !path.startsWith('/auth/')) { clearSession(); window.dispatchEvent(new CustomEvent('tl:unauthorized')) }
  if (!res.ok) {
    let msg = 'Có lỗi xảy ra'
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => d.msg).join('; ') : msg } catch { /* ignore */ }
    throw new ApiError(res.status, msg)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

const nf = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 })
const nf1 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 })
export const num = (n: number | undefined | null) => nf.format(Math.round(n ?? 0))
export const vnd = (n: number | undefined | null) => num(n) + ' ₫'
/** Compact vi-VN: 1,5 tr · 2,3 tỷ · 850 N */
export const short = (n: number | undefined | null) => {
  const v = n ?? 0, a = Math.abs(v)
  if (a >= 1e9) return nf1.format(v / 1e9) + ' tỷ'
  if (a >= 1e6) return nf1.format(v / 1e6) + ' tr'
  if (a >= 1e3) return nf.format(v / 1e3) + ' N'
  return nf.format(v)
}
/** Parse 'YYYY-MM-DD' (or ISO datetime) as a local date, avoiding UTC shift */
export const parseDate = (d: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d)
  return m ? new Date(+m[1], +m[2] - 1, +m[3]) : new Date(d)
}
const df = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' })
const dfLong = new Intl.DateTimeFormat('vi-VN', { weekday: 'long', day: '2-digit', month: '2-digit' })
export const fdate = (d?: string | null) => { if (!d) return ''; const x = parseDate(d); return isNaN(+x) ? d : df.format(x) }
export const fdateLong = (d?: string | null) => { if (!d) return ''; const x = parseDate(d); if (isNaN(+x)) return d; const s = dfLong.format(x); return s.charAt(0).toUpperCase() + s.slice(1) }
/** '2026-03' -> 'T3/26' */
export const fmonth = (m: string) => { const [y, mo] = String(m).split('-'); return mo ? `T${+mo}/${y.slice(2)}` : m }
/** '2026-03' -> 'Tháng 3/2026' */
export const fmonthLong = (m: string) => { const [y, mo] = String(m).split('-'); return mo ? `Tháng ${+mo}/${y}` : m }
/** Days from today until date (>=0) */
export const daysLeft = (d?: string | null) => d ? Math.max(0, Math.ceil((+parseDate(d) - Date.now()) / 864e5)) : 0
