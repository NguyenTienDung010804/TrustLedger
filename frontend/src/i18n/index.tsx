import { createContext, useCallback, useContext, useMemo, useState, useTransition, type ReactNode } from 'react'
import type { Dict } from './vi'
import { applyLang, loadDict, type Lang } from './store'

export type { Lang } from './store'
interface Ctx { t: Dict; lang: Lang; setLang: (l: Lang) => void; switching: boolean }
const I18nCtx = createContext<Ctx>(null as unknown as Ctx)
export const useI18n = () => useContext(I18nCtx)
export const useT = () => useContext(I18nCtx).t

export function I18nProvider({ lang: initial, dict, children }: { lang: Lang; dict: Dict; children: ReactNode }) {
  const [state, setState] = useState({ lang: initial, t: dict })
  const [switching, start] = useTransition()
  const setLang = useCallback((l: Lang) => {
    if (l === state.lang) return
    loadDict(l).then(d => { applyLang(l, d); start(() => setState({ lang: l, t: d })) })
  }, [state.lang])
  const v = useMemo(() => ({ ...state, setLang, switching }), [state, setLang, switching])
  return <I18nCtx.Provider value={v}>{children}</I18nCtx.Provider>
}

/** VI | EN segmented pill */
export function LangSwitch({ className = '', tone = 'light' }: { className?: string; tone?: 'light' | 'dark' }) {
  const { lang, setLang, t } = useI18n()
  const opts: { v: Lang; l: string; full: string }[] = [{ v: 'vi', l: 'VI', full: 'Tiếng Việt' }, { v: 'en', l: 'EN', full: 'English' }]
  return (
    <div role="radiogroup" aria-label={t.common.language} className={`inline-flex rounded-full p-0.5 text-xs font-semibold ${tone === 'dark' ? 'bg-white/15' : 'bg-slate-100 ring-1 ring-slate-200'} ${className}`}>
      {opts.map(o => {
        const on = lang === o.v
        return (
          <button key={o.v} type="button" role="radio" aria-checked={on} aria-label={o.full} lang={o.v} onClick={() => setLang(o.v)}
            className={`min-w-9 px-2.5 py-1 rounded-full transition-colors ${on ? (tone === 'dark' ? 'bg-white text-deep' : 'bg-white text-deep shadow-sm') : (tone === 'dark' ? 'text-white/80 hover:text-white' : 'text-slate-500 hover:text-slate-900')}`}>{o.l}</button>
        )
      })}
    </div>
  )
}
