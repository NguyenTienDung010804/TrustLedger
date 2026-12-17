import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Send, X } from 'lucide-react'
import { Badge, Button, useFetch, useToast, invalidate } from './ui'
import { downloadFile, fdatetime } from '../api'
import { useT, useI18n, type Lang } from '../i18n'

interface Issuance { id: string; recipient: string; copy_no: number; issued_at: string; status: string }
const OTHER = '__other__'
const statusTone: Record<string, 'success' | 'warning' | 'danger' | 'neutral'> = { valid: 'success', expired: 'warning', superseded: 'warning', revoked: 'danger' }

export default function IssueToBank({ pdfPath }: { pdfPath: string }) {
  const t = useT(), ti = t.issue, tv = t.verify, toast = useToast()
  const { lang: uiLang } = useI18n()
  const [open, setOpen] = useState(false)
  const [bank, setBank] = useState('')
  const [other, setOther] = useState('')
  const [lang, setLang] = useState<Lang>(uiLang)
  const [consent, setConsent] = useState(false)
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const dlg = useRef<HTMLDialogElement>(null)
  const banks = useFetch<{ id: number | string; name: string }[]>(open ? '/banks' : null)
  const list = useFetch<Issuance[]>('/passport/issuances')

  useEffect(() => { const d = dlg.current; if (!d) return; if (open && !d.open) d.showModal(); if (!open && d.open) d.close() }, [open])
  const bankList = banks.data ?? []
  const useFree = bank === OTHER || (!banks.loading && bankList.length === 0)
  const recipient = (useFree ? other : bank).trim()

  const submit = async (e: FormEvent) => {
    e.preventDefault(); setErr('')
    if (!recipient) { setErr(ti.needRecipient); return }
    if (!consent) { setErr(ti.needConsent); return }
    setBusy(true)
    try {
      const sep = pdfPath.includes('?') ? '&' : '?'
      await downloadFile(`${pdfPath}${sep}lang=${lang}&recipient=${encodeURIComponent(recipient)}`, `TrustLedger-Passport-${recipient.replace(/[^\p{L}\p{N}]+/gu, '_')}-${lang}.pdf`)
      toast(ti.ok); setOpen(false); setConsent(false); setBank(''); setOther('')
      invalidate('/passport/issuances'); list.reload()
    } catch (e2) { setErr((e2 as Error).message) } finally { setBusy(false) }
  }

  return (
    <div className="no-print">
      <Button variant="ghost" onClick={() => setOpen(true)} className="w-full sm:w-auto"><Send size={16} />{ti.open}</Button>

      {(list.data?.length ?? 0) > 0 && (
        <details className="group mt-3 rounded-xl bg-slate-50 ring-1 ring-slate-100">
          <summary className="cursor-pointer list-none p-3 text-sm font-medium">{ti.list} ({list.data!.length})</summary>
          <ul className="px-3 pb-3 divide-y divide-slate-200 text-sm">
            {list.data!.map(c => (
              <li key={c.id} className="py-2 flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="font-medium min-w-0 flex-1 truncate">{c.recipient}</span>
                <span className="text-xs text-muted tabular-nums">{ti.copy(c.copy_no)} · {fdatetime(c.issued_at)}</span>
                <Badge tone={statusTone[c.status] ?? 'neutral'}>{tv.status[c.status] ?? c.status}</Badge>
                <a className="font-mono text-xs text-primary underline w-full sm:w-auto break-all" href={`/verify/${encodeURIComponent(c.id)}`} target="_blank" rel="noopener noreferrer">{c.id}</a>
              </li>
            ))}
          </ul>
        </details>
      )}

      <dialog ref={dlg} onClose={() => setOpen(false)} aria-labelledby="issue-title"
        className="m-auto w-[calc(100%-1.5rem)] max-w-md rounded-2xl p-0 shadow-xl backdrop:bg-slate-900/40">
        <form onSubmit={submit} className="p-5 space-y-4">
          <div className="flex items-start gap-3">
            <div className="flex-1"><h2 id="issue-title" className="text-lg font-semibold text-deep">{ti.title}</h2><p className="text-sm text-muted mt-0.5">{ti.sub}</p></div>
            <button type="button" onClick={() => setOpen(false)} aria-label={ti.cancel} className="p-2 -m-2 rounded-lg hover:bg-slate-100"><X size={18} /></button>
          </div>
          <div>
            <label htmlFor="iss-bank" className="label">{ti.recipient}</label>
            {bankList.length > 0 && (
              <select id="iss-bank" className="input mt-1" value={bank} onChange={e => setBank(e.target.value)}>
                <option value="">{ti.pick}</option>
                {bankList.map(b => <option key={b.id} value={b.name}>{b.name}</option>)}
                <option value={OTHER}>{ti.other}</option>
              </select>
            )}
            {useFree && <input id={bankList.length ? 'iss-other' : 'iss-bank'} className="input mt-1" value={other} onChange={e => setOther(e.target.value)} placeholder={ti.otherPh} maxLength={120} />}
          </div>
          <fieldset>
            <legend className="label">{ti.lang}</legend>
            <div className="flex gap-2 mt-1">
              {(['vi', 'en'] as Lang[]).map(l => (
                <label key={l} className={`flex-1 text-center cursor-pointer rounded-xl px-3 py-2 text-sm ring-1 ${lang === l ? 'bg-primary text-white ring-primary' : 'ring-slate-200 hover:bg-slate-50'}`}>
                  <input type="radio" name="iss-lang" value={l} checked={lang === l} onChange={() => setLang(l)} className="sr-only" />{l === 'vi' ? 'Tiếng Việt' : 'English'}
                </label>
              ))}
            </div>
          </fieldset>
          <label className="flex items-start gap-2 text-sm text-slate-700">
            <input type="checkbox" required checked={consent} onChange={e => setConsent(e.target.checked)} className="mt-1 h-4 w-4 shrink-0" />{ti.consent}
          </label>
          {err && <p role="alert" className="text-sm text-rose-700">{err}</p>}
          <div className="flex flex-col-reverse sm:flex-row gap-2 sm:justify-end">
            <button type="button" className="btn btn-ghost" onClick={() => setOpen(false)}>{ti.cancel}</button>
            <Button type="submit" loading={busy} disabled={busy || !consent || !recipient}>{ti.submit}</Button>
          </div>
        </form>
      </dialog>
    </div>
  )
}
