import { getDict, getLang, localeOf } from './i18n/store'

export const API = (import.meta.env.VITE_API_URL as string | undefined) ?? 'http://localhost:8000/api/v1'

export interface User { id: number | string; email: string; role: 'hkd' | 'bank'; name: string; business_id?: number | string; bank_id?: number | string }
export interface Tx { id: number | string; date: string; amount: number; direction: 'in' | 'out'; description: string; counterparty?: string; category?: string; category_by?: string; is_anomaly?: boolean; source_kind?: string }

export class ApiError extends Error {
  status: number
  constructor(status: number, msg: string) { super(msg); this.status = status }
}

/** Seconds-since-epoch expiry from a JWT payload, or null if unreadable. */
const jwtExp = (t: string): number | null => {
  try { const b = t.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'); const e = JSON.parse(atob(b)).exp; return typeof e === 'number' ? e : null } catch { return null }
}
export const getToken = () => {
  const t = localStorage.getItem('tl_token')
  if (!t) return null
  const exp = jwtExp(t)
  if (exp == null || exp * 1000 <= Date.now()) { clearSession(); return null }
  return t
}
export const setSession = (token: string, user: User) => { localStorage.setItem('tl_token', token); localStorage.setItem('tl_user', JSON.stringify(user)) }
export const clearSession = () => { localStorage.removeItem('tl_token'); localStorage.removeItem('tl_user') }
export const getStoredUser = (): User | null => { if (!getToken()) return null; try { return JSON.parse(localStorage.getItem('tl_user') || 'null') } catch { return null } }

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal } = {}): Promise<T> {
  const headers: Record<string, string> = { 'Accept-Language': getLang(), 'X-Lang': getLang() }
  const t = getToken()
  if (t) headers.Authorization = `Bearer ${t}`
  let body: BodyInit | undefined
  if (opts.form) body = opts.form
  else if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body) }
  let res: Response
  try { res = await fetch(API + path, { method: opts.method ?? (body ? 'POST' : 'GET'), headers, body, signal: opts.signal }) }
  catch (e) { if ((e as Error)?.name === 'AbortError') throw e; throw new ApiError(0, getDict().common.network) }
  if (res.status === 401 && !path.startsWith('/auth/')) { clearSession(); window.dispatchEvent(new CustomEvent('tl:unauthorized')) }
  if (!res.ok) {
    let msg = getDict().common.error
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => d.msg).join('; ') : msg } catch { /* ignore */ }
    throw new ApiError(res.status, msg)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

type Fmt = { nf: Intl.NumberFormat; nf1: Intl.NumberFormat; df: Intl.DateTimeFormat; dfLong: Intl.DateTimeFormat; dt: Intl.DateTimeFormat; mShort: Intl.DateTimeFormat; mLong: Intl.DateTimeFormat }
const fmts: Record<string, Fmt> = {}
const F = (): Fmt => {
  const loc = localeOf()
  return fmts[loc] ??= {
    nf: new Intl.NumberFormat(loc, { maximumFractionDigits: 0 }),
    nf1: new Intl.NumberFormat(loc, { maximumFractionDigits: 1 }),
    df: new Intl.DateTimeFormat(loc, { day: '2-digit', month: '2-digit', year: 'numeric' }),
    dfLong: new Intl.DateTimeFormat(loc, { weekday: 'long', day: '2-digit', month: '2-digit' }),
    dt: new Intl.DateTimeFormat(loc, { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', timeZoneName: 'short' }),
    mShort: new Intl.DateTimeFormat(loc, { month: 'short', year: '2-digit' }),
    mLong: new Intl.DateTimeFormat(loc, { month: 'long', year: 'numeric' }),
  }
}
export const num = (n: number | undefined | null) => F().nf.format(Math.round(n ?? 0))
export const num1 = (n: number | undefined | null, digits = 1) => (n ?? 0).toLocaleString(localeOf(), { maximumFractionDigits: digits })
export const num2 = (n: number | undefined | null) => (n ?? 0).toLocaleString(localeOf(), { minimumFractionDigits: 2, maximumFractionDigits: 2 })
export const pct = (n: number | undefined | null, digits = 1) => n == null || !isFinite(n) ? '-' : num1(n, digits) + '%'
export const vnd = (n: number | undefined | null) => num(n) + ' ₫'
/** Compact: vi 1,5 tr · 2,3 tỷ · 850 N, en 1.5M · 2.3B · 850K */
export const short = (n: number | undefined | null) => {
  const v = n ?? 0, a = Math.abs(v), { nf, nf1 } = F(), en = getLang() === 'en'
  if (a >= 1e9) return nf1.format(v / 1e9) + (en ? 'B' : ' tỷ')
  if (a >= 1e6) return nf1.format(v / 1e6) + (en ? 'M' : ' tr')
  if (a >= 1e3) return nf.format(v / 1e3) + (en ? 'K' : ' N')
  return nf.format(v)
}
/** Parse 'YYYY-MM-DD' (or ISO datetime) as a local date, avoiding UTC shift */
export const parseDate = (d: string) => {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d)
  return m ? new Date(+m[1], +m[2] - 1, +m[3]) : new Date(d)
}
export const fdate = (d?: string | null) => { if (!d) return ''; const x = parseDate(d); return isNaN(+x) ? d : F().df.format(x) }
export const fdatetime = (d?: string | null) => { if (!d) return ''; const x = new Date(d); return isNaN(+x) ? d : F().dt.format(x) }
export const fdateLong = (d?: string | null) => { if (!d) return ''; const x = parseDate(d); if (isNaN(+x)) return d; const s = F().dfLong.format(x); return s.charAt(0).toUpperCase() + s.slice(1) }
const ym = (m: string) => { const [y, mo] = String(m).split('-'); return mo ? new Date(+y, +mo - 1, 1) : null }
/** '2026-03' -> 'T3/26' | 'Mar 26' */
export const fmonth = (m: string) => { const d = ym(m); if (!d) return m; return getLang() === 'en' ? F().mShort.format(d) : `T${d.getMonth() + 1}/${String(d.getFullYear()).slice(2)}` }
/** '2026-03' -> 'Tháng 3/2026' | 'March 2026' */
export const fmonthLong = (m: string) => { const d = ym(m); if (!d) return m; return getLang() === 'en' ? F().mLong.format(d) : `Tháng ${d.getMonth() + 1}/${d.getFullYear()}` }
/** Days from today until date (>=0) */
export const daysLeft = (d?: string | null) => d ? Math.max(0, Math.ceil((+parseDate(d) - Date.now()) / 864e5)) : 0

/** Download a binary endpoint with the auth header and save it as a file. */
export async function downloadFile(path: string, filename: string) {
  const headers: Record<string, string> = { 'Accept-Language': getLang(), 'X-Lang': getLang() }
  const t = getToken()
  if (t) headers.Authorization = `Bearer ${t}`
  let res: Response
  try { res = await fetch(API + path, { headers }) } catch { throw new ApiError(0, getDict().common.network) }
  if (res.status === 401) { clearSession(); window.dispatchEvent(new CustomEvent('tl:unauthorized')) }
  if (!res.ok) {
    let msg = getDict().common.error
    try { const j = await res.json(); if (typeof j.detail === 'string') msg = j.detail } catch { /* ignore */ }
    throw new ApiError(res.status, msg)
  }
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 4000)
}
