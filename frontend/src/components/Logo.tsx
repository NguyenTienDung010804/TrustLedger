import { useState } from 'react'

/** Single source of truth for the TrustLedger brand mark.
 *  Drop the final artwork at public/brand/logo-mark.png; until it exists the inline "ledger seal" is shown. */
export const BRAND_MARK_SRC = '/brand/logo-mark-128.webp'

function Mark({ size }: { size: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 64 64" aria-hidden="true" className="shrink-0">
      <path fill="#3B82F6" d="M32 4c11.6 0 21 9 21 20.2 0 5.6-2.4 10.7-6.3 14.4L52 55.2c.9 2.9-1.3 5.8-4.3 5.8H16.3c-3 0-5.2-2.9-4.3-5.8l5.3-16.6C13.4 34.9 11 29.8 11 24.2 11 13 20.4 4 32 4z" />
      <rect x="20" y="36" width="7" height="14" rx="2.5" fill="#F5F7FB" /><rect x="28.5" y="29" width="7" height="21" rx="2.5" fill="#F5F7FB" /><rect x="37" y="21" width="7" height="29" rx="2.5" fill="#F5F7FB" />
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
        : <img src={BRAND_MARK_SRC} width={size} height={size} alt="" aria-hidden="true" decoding="async" className="shrink-0 object-contain" onError={() => { brandMissing = true; setFail(true) }} />}
      {full && <span className={`font-semibold text-[17px] tracking-[-0.01em] ${light ? 'text-white' : 'text-ink'}`}>TrustLedger</span>}
    </span>
  )
}
