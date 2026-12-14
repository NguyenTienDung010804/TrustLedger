import { useId } from 'react'

export default function Logo({ size = 40, text = false, light = false }: { size?: number; text?: boolean; light?: boolean }) {
  const id = useId().replace(/:/g, '')
  return (
    <span className="inline-flex items-center gap-2">
      <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" style={{ filter: 'drop-shadow(0 6px 6px rgba(30,58,138,.35))' }}>
        <defs>
          <linearGradient id={`a${id}`} x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#67E8F9" /><stop offset=".45" stopColor="#2563EB" /><stop offset="1" stopColor="#1E3A8A" /></linearGradient>
          <linearGradient id={`b${id}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#fff" stopOpacity=".55" /><stop offset="1" stopColor="#fff" stopOpacity="0" /></linearGradient>
        </defs>
        <path d="M32 4 55 12v18c0 15-10 25-23 30C19 55 9 45 9 30V12z" fill={`url(#a${id})`} />
        <path d="M32 4 55 12v18c0 15-10 25-23 30z" fill="#1E3A8A" opacity=".25" />
        <path d="M32 4 55 12v10C44 20 38 16 32 12 26 16 20 20 9 22V12z" fill={`url(#b${id})`} />
        <path d="M21 32l8 8 15-17" fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
      {text && <span className={`font-extrabold text-xl tracking-tight ${light ? 'text-white' : 'text-deep'}`}>Trust<span className="text-accent">Ledger</span></span>}
    </span>
  )
}
