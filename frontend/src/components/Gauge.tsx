import { useT } from '../i18n'
import { useEffect, useId, useState } from 'react'

export function Gauge({ score, max = 100, label }: { score: number; max?: number; label?: string }) {
  const t = useT()
  const lbl = label ?? t.common.score
  const id = useId().replace(/:/g, '')
  const r = 70, c = Math.PI * r, p = Math.max(0, Math.min(1, score / max))
  const [shown, setShown] = useState(0)
  useEffect(() => { const t = requestAnimationFrame(() => setShown(p)); return () => cancelAnimationFrame(t) }, [p])
  return (
    <svg viewBox="0 0 180 110" className="w-full max-w-[260px] mx-auto" role="img" aria-label={`${lbl}: ${t.common.outOf(Math.round(score), max)}`}>
      <defs><linearGradient id={`g${id}`} x1="0" x2="1"><stop offset="0" stopColor="#06B6D4" /><stop offset="1" stopColor="#1E3A8A" /></linearGradient></defs>
      <path d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke="#e2e8f0" strokeWidth="14" strokeLinecap="round" />
      <path className="gauge-arc" d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke={`url(#g${id})`} strokeWidth="14" strokeLinecap="round" strokeDasharray={`${c * shown} ${c}`} />
      <text x="90" y="82" textAnchor="middle" fontSize="34" fontWeight="700" fill="#1E3A8A">{Math.round(score)}</text>
      <text x="90" y="100" textAnchor="middle" fontSize="10" fill="#64748b">{t.common.points(max)}</text>
    </svg>
  )
}
