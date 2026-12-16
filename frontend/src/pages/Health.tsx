import { PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { HealthView, type H } from '../components/HealthView'

export default function Health() {
  const f = useFetch<H>('/health')
  return (<><PageTitle title="Sức khỏe tài chính" sub="5 trụ cột đánh giá từ dòng tiền thật" /><Page f={f} skel={<Skeleton className="h-72" />}>{d => <HealthView d={d} />}</Page></>)
}
