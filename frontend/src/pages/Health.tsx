import { PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { HealthView, type H } from '../components/HealthView'
import { useT } from '../i18n'

export default function Health() {
  const f = useFetch<H>('/health')
  const t = useT()
  return (<><PageTitle title={t.health.title} sub={t.health.sub} /><Page f={f} skel={<Skeleton className="h-72" />}>{d => <HealthView d={d} />}</Page></>)
}
