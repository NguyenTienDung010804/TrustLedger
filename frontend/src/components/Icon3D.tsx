export type Icon3DName =
  | 'assistant' | 'bank' | 'bell' | 'cafe' | 'checklist' | 'cic' | 'consent' | 'evidence' | 'fashion'
  | 'growth' | 'home' | 'key' | 'ledger' | 'passport' | 'pdf' | 'produce' | 'qr' | 'receipt'
  | 'settings' | 'shield' | 'store' | 'tax' | 'upload' | 'user' | 'wallet'

export default function Icon3D({ name, size = 40, className = '' }: { name: Icon3DName; size?: number; className?: string }) {
  return (
    <img src={`/brand/icons/${name}.webp`} width={size} height={size} alt="" aria-hidden loading="eager" decoding="async" draggable={false}
      className={`object-contain shrink-0 select-none ${className}`} style={{ width: size, height: size }} />
  )
}
