import { Printer } from 'lucide-react'
import { Card, PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { PassportCard, Stress, type P } from '../components/PassportCard'

export default function Passport() {
  const f = useFetch<P>('/passport')
  return (
    <>
      <PageTitle title="Hộ chiếu tín dụng" sub="Ngân hàng chỉ xem được khi bạn cấp quyền" right={<button className="btn btn-ghost no-print" onClick={() => window.print()}><Printer size={16} />In</button>} />
      <Page f={f} skel={<Skeleton className="h-64" />}>{p => (
        <div className="space-y-4">
          <PassportCard p={p} />
          <Card><h2 className="text-base font-semibold mb-2">Lý do xếp hạng</h2><ul className="list-disc pl-5 text-sm space-y-1 text-slate-700">{p.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul></Card>
          <Stress path="/passport/stress" />
        </div>
      )}</Page>
    </>
  )
}
