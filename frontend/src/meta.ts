import { useEffect } from 'react'

const ORIGIN = 'https://trust-ledger-coral.vercel.app'

function set(sel: string, attr: string, value: string) {
  const el = document.querySelector(sel)
  if (!el) return () => {}
  const prev = el.getAttribute(attr); el.setAttribute(attr, value)
  return () => { if (prev !== null) el.setAttribute(attr, prev) }
}

/** Per-route title, description, og/twitter tags and canonical link. Restores previous values on unmount. */
export function useMeta(title: string, desc?: string, path?: string) {
  useEffect(() => {
    document.title = title
    const undo: (() => void)[] = [
      set('meta[property="og:title"]', 'content', title),
      set('meta[name="twitter:title"]', 'content', title),
    ]
    if (desc) undo.push(set('meta[name="description"]', 'content', desc), set('meta[property="og:description"]', 'content', desc), set('meta[name="twitter:description"]', 'content', desc))
    if (path != null) undo.push(set('link[rel="canonical"]', 'href', ORIGIN + path), set('meta[property="og:url"]', 'content', ORIGIN + path))
    return () => undo.forEach(f => f())
  }, [title, desc, path])
}
