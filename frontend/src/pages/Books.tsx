import { useState } from 'react'
import { Printer } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton, Segmented } from '../components/ui'
import { vnd, fdate, fmonthLong } from '../api'
import { useT } from '../i18n'

interface S1 { rows: { date: string; description: string; amount: number }[]; total: number }
interface S2 { rate: number; rows: { month: string; revenue: number; vat: number; pit: number }[]; total_revenue: number; total_tax: number }

export default function Books() {
  const tb = useT().books
  const [tab, setTab] = useState<'s1a' | 's2a'>('s1a')
  const f1 = useFetch<S1>(tab === 's1a' ? '/books/s1a' : null)
  const f2 = useFetch<S2>(tab === 's2a' ? '/books/s2a' : null)
  return (
    <>
      <PageTitle title={tb.title} right={<button className="btn btn-ghost no-print" onClick={() => window.print()}><Printer size={16} />{tb.print}</button>} />
      <div className="mb-4"><Segmented label={tb.kind} value={tab} onChange={setTab} options={[{ v: 's1a', l: tb.s1 }, { v: 's2a', l: tb.s2 }]} /></div>
      {tab === 's1a' ? (
        <Page f={f1} skel={<Skeleton className="h-64" />}>{d => (
          <Card><h2 className="text-base font-semibold mb-1">{tb.s1Title}</h2>
            <table className="w-full text-sm tabular-nums mt-2"><thead><tr className="text-left text-muted border-b"><th className="py-2">{tb.date}</th><th>{tb.desc}</th><th className="text-right">{tb.amount}</th></tr></thead>
              <tbody>{d.rows.map((r, i) => <tr key={i} className="border-b border-slate-100"><td className="py-1.5 pr-2 whitespace-nowrap">{fdate(r.date)}</td><td>{r.description}</td><td className="text-right whitespace-nowrap">{vnd(r.amount)}</td></tr>)}</tbody>
              <tfoot><tr className="font-bold"><td colSpan={2} className="py-2">{tb.total}</td><td className="text-right">{vnd(d.total)}</td></tr></tfoot></table></Card>
        )}</Page>
      ) : (
        <Page f={f2} skel={<Skeleton className="h-64" />}>{d => (
          <Card><h2 className="text-base font-semibold mb-1">{tb.s2Title(d.rate)}</h2>
            <div className="overflow-x-auto"><table className="w-full text-sm tabular-nums mt-2"><thead><tr className="text-left text-muted border-b"><th className="py-2">{tb.month}</th><th className="text-right">{tb.revenue}</th><th className="text-right">{tb.vat}</th><th className="text-right">{tb.pit}</th></tr></thead>
              <tbody>{d.rows.map((r, i) => <tr key={i} className="border-b border-slate-100"><td className="py-1.5">{fmonthLong(r.month)}</td><td className="text-right">{vnd(r.revenue)}</td><td className="text-right">{vnd(r.vat)}</td><td className="text-right">{vnd(r.pit)}</td></tr>)}</tbody>
              <tfoot><tr className="font-bold"><td className="py-2">{tb.sum}</td><td className="text-right">{vnd(d.total_revenue)}</td><td className="text-right" colSpan={2}>{tb.tax}: {vnd(d.total_tax)}</td></tr></tfoot></table></div></Card>
        )}</Page>
      )}
    </>
  )
}
