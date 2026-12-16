import { useT } from '../i18n'
import { Card, Grade } from './ui'
import { Gauge } from './Gauge'

export interface H { score: number; grade: string; pillars: { key: string; name: string; score: number; max: number; reason: string }[] }

export function HealthView({ d }: { d: H }) {
  const t = useT()
  return (
    <div className="grid md:grid-cols-3 gap-4">
      <Card className="text-center"><Gauge score={d.score} label={t.health.gauge} /><div className="mt-2 flex items-center justify-center gap-2"><span className="text-sm text-muted">{t.health.rank}</span><Grade g={d.grade} /></div></Card>
      <Card className="md:col-span-2 space-y-4">
        {d.pillars.map(p => (
          <div key={p.key}>
            <div className="flex justify-between text-sm"><span className="font-medium">{p.name}</span><span className="text-muted tabular-nums">{p.score}/{p.max}</span></div>
            <div className="h-2.5 rounded-full bg-slate-100 mt-1 overflow-hidden"><div className="h-full rounded-full bg-gradient-to-r from-accent to-primary" style={{ width: `${Math.min(100, (p.score / p.max) * 100)}%` }} /></div>
            <p className="text-xs text-muted mt-1">{p.reason}</p>
          </div>
        ))}
      </Card>
    </div>
  )
}
