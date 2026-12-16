// Non-React language state, shared by api.ts formatters and the React provider.
import type { Dict } from './vi'
export type Lang = 'vi' | 'en'
export const LANGS: Lang[] = ['vi', 'en']
const KEY = 'tl_lang'

export function initialLang(): Lang {
  try {
    const s = localStorage.getItem(KEY)
    if (s === 'vi' || s === 'en') return s
  } catch { /* ignore */ }
  const n = (typeof navigator !== 'undefined' ? navigator.language : 'vi') || 'vi'
  return n.toLowerCase().startsWith('vi') ? 'vi' : 'en'
}

let cur: Lang = 'vi'
let dict: Dict | null = null
export const getLang = () => cur
export const getDict = () => dict as Dict
export const localeOf = (l: Lang = cur) => (l === 'en' ? 'en-US' : 'vi-VN')

export function applyLang(l: Lang, d: Dict) {
  cur = l; dict = d
  try { localStorage.setItem(KEY, l) } catch { /* ignore */ }
  if (typeof document !== 'undefined') document.documentElement.lang = l
}

export const loadDict = (l: Lang): Promise<Dict> =>
  l === 'en' ? import('./en').then(m => m.default) : import('./vi').then(m => m.default)
