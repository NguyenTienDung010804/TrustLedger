import { useState } from 'react'

/** Single source of truth for the TrustLedger brand mark.
 *  Drop the final artwork at public/brand/logo-mark.png; until it exists the inline "ledger seal" is shown. */
export const BRAND_MARK_SRC = '/brand/logo-mark.png'

function Mark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className="shrink-0">
      <rect width="64" height="64" rx="16" fill="var(--color-primary)" />
      <path d="M17 24h30" stroke="#fff" strokeWidth="5" strokeLinecap="round" />
      <path d="M17 38h17l5 5 9-12" fill="none" stroke="#fff" strokeWidth="5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

let brandMissing = false

export default function Logo({ size = 40, text = false, light = false, variant }: { size?: number; text?: boolean; light?: boolean; variant?: 'mark' | 'full' }) {
  const [fail, setFail] = useState(brandMissing)
  const full = variant ? variant === 'full' : text
  return (
    <span className="inline-flex items-center gap-2">
      {fail
        ? <Mark size={size} />
        : <img src={BRAND_MARK_SRC} width={size} height={size} alt="" aria-hidden="true" decoding="async" className="shrink-0 rounded-[22%]" onError={() => { brandMissing = true; setFail(true) }} />}
      {full && <span className={`font-semibold text-[17px] tracking-[-0.01em] ${light ? 'text-white' : 'text-ink'}`}>TrustLedger</span>}
    </span>
  )
}
