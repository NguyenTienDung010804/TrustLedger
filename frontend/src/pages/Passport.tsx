import { PageTitle, Page, useFetch, Skeleton } from '../components/ui'
import { PassportView, type P } from '../components/PassportView'
import { useI18n } from '../i18n'

const Skel = () => (
  <div className="space-y-4" aria-hidden>
    <Skeleton className="h-72 !rounded-3xl" />
    <div className="flex gap-2"><Skeleton className="h-10 w-44" /><Skeleton className="h-10 w-44" /></div>
    <Skeleton className="h-48" /><Skeleton className="h-64" />
  </div>
)

export default function Passport() {
  const { t, lang } = useI18n()
  const f = useFetch<P>(`/passport?lang=${lang}`)
  return (
    <>
      <PageTitle title={t.passport.title} sub={t.passport.sub} />
      <Page f={f} skel={<Skel />}>{p => (
        <div className={`transition-opacity duration-200 ${f.loading ? 'opacity-70' : ''}`}>
          <PassportView p={p} pdfPath="/passport/pdf" stressPath="/passport/stress" onRefresh={f.reload} />
        </div>
      )}</Page>
    </>
  )
}
