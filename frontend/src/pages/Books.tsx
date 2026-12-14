import { useState } from 'react'
import { Printer } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { vnd, fdate } from '../api'

interface S1 { rows: { date: string; description: string; amount: number }[]; total: number }
interface S2 { rate: number; rows: { month: string; revenue: number; vat: number; pit: number }[]; total_revenue: number; total_tax: number }

export default function Books() {
  const [tab, setTab] = useState<'s1a' | 's2a'>('s1a')
  const f1 = useFetch<S1>(tab === 's1a' ? '/books/s1a' : null)
  const f2 = useFetch<S2>(tab === 's2a' ? '/books/s2a' : null)
  return (
    <>
      <PageTitle title="Sổ sách kế toán" right={<button className="btn btn-ghost no-print" onClick={() => window.print()}><Printer size={16} />In sổ</button>} />
      <div className="flex rounded-xl bg-white border p-1 w-fit mb-4 no-print">{(['s1a', 's2a'] as const).map(t => <button key={t} onClick={() => setTab(t)} className={`px-4 py-1.5 rounded-lg text-sm font-semibold ${tab === t ? 'bg-primary text-white' : 'text-slate-600'}`}>{t.toUpperCase()}</button>)}</div>
      {tab === 's1a' ? (
        <Page f={f1} skel={<Skeleton className="h-64" />}>{d => (
          <Card><h2 className="font-bold mb-1">Sổ S1a - Doanh thu bán hàng hóa, dịch vụ</h2>
            <table className="w-full text-sm mt-2"><thead><tr className="text-left text-slate-500 border-b"><th className="py-2">Ngày</th><th>Diễn giải</th><th className="text-right">Số tiền</th></tr></thead>
              <tbody>{d.rows.map((r, i) => <tr key={i} className="border-b border-slate-100"><td className="py-1.5 pr-2 whitespace-nowrap">{fdate(r.date)}</td><td>{r.description}</td><td className="text-right whitespace-nowrap">{vnd(r.amount)}</td></tr>)}</tbody>
              <tfoot><tr className="font-bold"><td colSpan={2} className="py-2">Tổng cộng</td><td className="text-right">{vnd(d.total)}</td></tr></tfoot></table></Card>
        )}</Page>
      ) : (
        <Page f={f2} skel={<Skeleton className="h-64" />}>{d => (
          <Card><h2 className="font-bold mb-1">Sổ S2a - Doanh thu và thuế (tỷ lệ {d.rate}%)</h2>
            <div className="overflow-x-auto"><table className="w-full text-sm mt-2"><thead><tr className="text-left text-slate-500 border-b"><th className="py-2">Tháng</th><th className="text-right">Doanh thu</th><th className="text-right">GTGT</th><th className="text-right">TNCN</th></tr></thead>
              <tbody>{d.rows.map((r, i) => <tr key={i} className="border-b border-slate-100"><td className="py-1.5">{r.month}</td><td className="text-right">{vnd(r.revenue)}</td><td className="text-right">{vnd(r.vat)}</td><td className="text-right">{vnd(r.pit)}</td></tr>)}</tbody>
              <tfoot><tr className="font-bold"><td className="py-2">Tổng</td><td className="text-right">{vnd(d.total_revenue)}</td><td className="text-right" colSpan={2}>Thuế: {vnd(d.total_tax)}</td></tr></tfoot></table></div></Card>
        )}</Page>
      )}
    </>
  )
}
