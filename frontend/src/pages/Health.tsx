import { Card, PageTitle, Page, useFetch, Grade, Skeleton } from '../components/ui'

export interface H { score: number; grade: string; pillars: { key: string; name: string; score: number; max: number; reason: string }[] }

export function Gauge({ score, max = 100 }: { score: number; max?: number }) {
  const r = 70, c = Math.PI * r, p = Math.max(0, Math.min(1, score / max))
  return (
    <svg viewBox="0 0 180 110" className="w-full max-w-[260px] mx-auto">
      <defs><linearGradient id="gg" x1="0" x2="1"><stop offset="0" stopColor="#06B6D4" /><stop offset="1" stopColor="#1E3A8A" /></linearGradient></defs>
      <path d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke="#e2e8f0" strokeWidth="14" strokeLinecap="round" />
      <path d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke="url(#gg)" strokeWidth="14" strokeLinecap="round" strokeDasharray={`${c * p} ${c}`} />
      <text x="90" y="82" textAnchor="middle" fontSize="34" fontWeight="800" fill="#1E3A8A">{Math.round(score)}</text>
      <text x="90" y="100" textAnchor="middle" fontSize="10" fill="#64748b">/ {max} điểm</text>
    </svg>
  )
}

export function HealthView({ d }: { d: H }) {
  return (
    <div className="grid md:grid-cols-3 gap-4">
      <Card className="text-center"><Gauge score={d.score} /><div className="mt-2 flex items-center justify-center gap-2"><span className="text-sm text-slate-500">Xếp hạng</span><Grade g={d.grade} /></div></Card>
      <Card className="md:col-span-2 space-y-4">
        {d.pillars.map(p => (
          <div key={p.key}>
            <div className="flex justify-between text-sm"><span className="font-medium">{p.name}</span><span className="text-slate-500">{p.score}/{p.max}</span></div>
            <div className="h-2.5 rounded-full bg-slate-200 mt-1 overflow-hidden"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: `${Math.min(100, (p.score / p.max) * 100)}%` }} /></div>
            <p className="text-xs text-slate-500 mt-1">{p.reason}</p>
          </div>
        ))}
      </Card>
    </div>
  )
}

export default function Health() {
  const f = useFetch<H>('/health')
  return (<><PageTitle title="Sức khỏe tài chính" /><Page f={f} skel={<Skeleton className="h-72" />}>{d => <HealthView d={d} />}</Page></>)
}
