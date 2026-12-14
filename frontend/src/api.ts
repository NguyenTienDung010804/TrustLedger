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

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; form?: FormData } = {}): Promise<T> {
  const headers: Record<string, string> = {}
  const t = getToken()
  if (t) headers.Authorization = `Bearer ${t}`
  let body: BodyInit | undefined
  if (opts.form) body = opts.form
  else if (opts.body !== undefined) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(opts.body) }
  let res: Response
  try { res = await fetch(API + path, { method: opts.method ?? (body ? 'POST' : 'GET'), headers, body }) }
  catch { throw new ApiError(0, 'Không kết nối được máy chủ') }
  if (res.status === 401 && !path.startsWith('/auth/login')) { clearSession(); if (location.pathname !== '/login') location.href = '/login' }
  if (!res.ok) {
    let msg = 'Có lỗi xảy ra'
    try { const j = await res.json(); msg = typeof j.detail === 'string' ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: any) => d.msg).join('; ') : msg } catch { /* ignore */ }
    throw new ApiError(res.status, msg)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const vnd = (n: number | undefined | null) => new Intl.NumberFormat('vi-VN').format(Math.round(n ?? 0)) + ' ₫'
export const short = (n: number) => { const a = Math.abs(n); return a >= 1e9 ? (n / 1e9).toFixed(1) + ' tỷ' : a >= 1e6 ? (n / 1e6).toFixed(1) + ' tr' : a >= 1e3 ? (n / 1e3).toFixed(0) + 'k' : String(n) }
export const fdate = (d?: string | null) => d ? new Date(d).toLocaleDateString('vi-VN') : ''
