import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { CalendarPlus, Camera, MessageCircle } from 'lucide-react'
import { api } from '../lib/api'
import type { EventItem } from '../lib/types'
import { meta } from '../lib/status'
import { dateTime, relative, time } from '../lib/format'
import { deviceId } from '../lib/photo'
import StatusHero from '../components/StatusHero'
import Readings from '../components/Readings'
import Checklist from '../components/Checklist'
import Timeline from '../components/Timeline'
import Capture from '../components/Capture'
import { AudioButton, DeviceVoiceButton, LANGS, waLink } from '../components/Announcements'
import { Logo } from '../components/Shell'
import { Button, ErrorNote, Section, Spinner, inputCls } from '../components/ui'

const REPORTS = [
  ['worsening', 'Fog getting worse'], ['improving', 'Visibility improving'], ['rain', 'Rain started'],
  ['slippery', 'Ground is slippery'], ['smoke', 'Smoke or burning nearby'],
] as const

function ics(ev: EventItem) {
  const s = new Date(ev.startTime)
  const e = new Date(s.getTime() + (ev.durationMin ?? 90) * 60000)
  const f = (d: Date) => d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '')
  const body = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//DawnReady//EN', 'BEGIN:VEVENT', `UID:${ev.eventId}@dawnready`,
    `DTSTAMP:${f(new Date())}`, `DTSTART:${f(s)}`, `DTEND:${f(e)}`, `SUMMARY:${ev.name}`,
    `LOCATION:${ev.venues[0]?.name ?? ''}`, `DESCRIPTION:Check status before leaving: ${location.href}`,
    'BEGIN:VALARM', 'TRIGGER:-PT45M', 'ACTION:DISPLAY', 'DESCRIPTION:Check DawnReady status', 'END:VALARM', 'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
  return URL.createObjectURL(new Blob([body], { type: 'text/calendar' }))
}

export default function PublicEvent() {
  const { id = '' } = useParams()
  const [lang, setLang] = useState('en')
  const [email, setEmail] = useState('')
  const [showCapture, setShowCapture] = useState(false)
  const q = useQuery({ queryKey: ['public', id], refetchInterval: 20000, queryFn: () => api<{ event: EventItem }>(`/public/events/${id}`) })
  const sub = useMutation({ mutationFn: () => api<{ message: string }>(`/public/events/${id}/subscribe`, { body: { email } }) })
  const report = useMutation({ mutationFn: (type: string) => api<{ reassessed?: string }>(`/public/events/${id}/reports`, { body: { type, deviceId: deviceId() } }) })

  if (q.isLoading) return <div className="mx-auto max-w-xl p-6"><Spinner label="Checking the latest status" /></div>
  if (q.error) return <div className="mx-auto max-w-xl p-6"><ErrorNote error={q.error} /></div>
  const ev = q.data!.event
  const latest = ev.latest
  const ann = ev.announcement
  const m = meta(ev.status)

  return (
    <div className="mx-auto max-w-2xl px-3 pb-16 pt-3 sm:px-5">
      <div className="mb-3 flex items-center justify-between px-1"><Logo /><span className="text-xs text-slate-ink">Updates every 20 seconds</span></div>
      <StatusHero status={ev.status} latest={latest} size="md" title={ev.name}
        subtitle={<>{ev.profile?.label} at {ev.venues[0]?.name}<br />{dateTime(ev.startTime)}, starts {relative(ev.startTime)}</>} />

      {ev.override && (
        <p className="mt-3 rounded-2xl bg-hold/25 p-4 text-sm"><strong>The organiser has chosen to proceed</strong> despite a {meta(ev.override.fromStatus).word.toLowerCase()} recommendation. Their reason: "{ev.override.reason}"</p>
      )}

      <div className="mt-5 space-y-8">
        {ann && (
          <section aria-label="Announcement" className="rounded-2xl bg-white p-4 sm:p-5">
            <div className="mb-3 flex flex-wrap gap-1" role="tablist">
              {LANGS.map(l => <button key={l.id} role="tab" aria-selected={lang === l.id} onClick={() => setLang(l.id)}
                className={`rounded-lg px-3 py-1.5 text-sm font-semibold lang-${l.id} ${lang === l.id ? 'bg-ink text-white' : 'hover:bg-ink/5'}`}>{l.label}</button>)}
            </div>
            <p className={`lang-${lang} whitespace-pre-line text-[17px] leading-relaxed`}>{(ann.texts[lang] ?? ann.texts.en).split('\n')[0]}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <AudioButton url={ann.audioUrls?.en} label="Listen" />
              <AudioButton url={ann.audioUrls?.hi} label="हिन्दी में सुनें" />
              {lang === 'ta' && <DeviceVoiceButton text={ann.texts.ta} lang="ta-IN" label="தமிழில் கேளுங்கள்" />}
            </div>
            <p className="mt-2 text-xs text-slate-ink">Posted {relative(ann.at)}{ann.status !== ev.status && '. The status has changed since; see above.'}</p>
          </section>
        )}

        <Section title="What you should do">
          <Checklist items={latest?.advisory?.participantChecklist} />
          {latest?.advisory?.sensitiveNote && <p className="mt-4 rounded-xl bg-white p-3 text-sm"><strong>Asthma, children, older adults:</strong> {latest.advisory.sensitiveNote}</p>}
          {ev.nextCheck && <p className="mt-4 text-sm">Next check at <strong>{time(ev.nextCheck)}</strong> ({relative(ev.nextCheck)}).</p>}
        </Section>

        {latest && (
          <Section title="Why" note={latest.groundStatus === 'forecast_only' ? 'Based on the forecast. No one has verified the ground yet.' : latest.groundStatus === 'verified' ? 'Confirmed by a photo from the venue.' : 'Includes a participant photo (unverified).'}>
            <ul className="space-y-2">{latest.reasons.map(r => <li key={r} className="flex gap-2"><span className="mt-2 h-2 w-2 shrink-0 rounded-full" style={{ background: m.color }} />{r}</li>)}</ul>
            {latest.ground?.photoUrl && <img src={latest.ground.photoUrl} alt="Latest photo from the venue" className="mt-4 w-full rounded-2xl" />}
          </Section>
        )}

        <Section title="At the venue already?" note="Your quick report helps the organiser. Reports can add caution but never turn the status to Go.">
          <div className="flex flex-wrap gap-2">
            {REPORTS.map(([k, label]) => (
              <button key={k} disabled={report.isPending} onClick={() => report.mutate(k)}
                className="rounded-full border border-ink/20 bg-white px-3.5 py-2 text-sm font-semibold hover:border-ink/40 disabled:opacity-50">{label}</button>
            ))}
          </div>
          {report.isSuccess && <p className="mt-2 text-sm text-go">Thanks, your report was recorded{report.data.reassessed ? ` and triggered a fresh check (${meta(report.data.reassessed).word})` : ''}.</p>}
          <ErrorNote error={report.error} />
          <div className="mt-4">
            {showCapture ? <Capture eventId={id} mode="participant" onDone={() => q.refetch()} /> : (
              <Button variant="ghost" onClick={() => setShowCapture(true)}><Camera className="h-4 w-4" />{ev.photoRequest ? 'The organiser needs a ground photo — add one' : 'Add a ground photo'}</Button>
            )}
          </div>
        </Section>

        <Section title="Get updates">
          <form className="flex flex-col gap-2 sm:flex-row" onSubmit={e => { e.preventDefault(); sub.mutate() }}>
            <input type="email" required className={inputCls} placeholder="you@example.com" value={email} onChange={e => setEmail(e.target.value)} aria-label="Email for status updates" />
            <Button type="submit" busy={sub.isPending}>Email me changes</Button>
          </form>
          {sub.isSuccess && <p className="mt-2 text-sm text-go">{sub.data.message}</p>}
          <ErrorNote error={sub.error} />
          <div className="mt-3 flex flex-wrap gap-2">
            <a href={waLink(`${ev.name} — live status: ${location.href}`)} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-[#1FA855] px-4 py-2.5 text-sm font-semibold text-white"><MessageCircle className="h-4 w-4" />Share on WhatsApp</a>
            <a href={ics(ev)} download={`${ev.name}.ics`} className="inline-flex items-center gap-2 rounded-xl border border-ink/20 bg-white px-4 py-2.5 text-sm font-semibold"><CalendarPlus className="h-4 w-4" />Add to calendar</a>
          </div>
        </Section>

        {latest && <Section title="Conditions"><Readings env={latest.env} compact /></Section>}
        {ev.timeline && <Section title="Status history"><Timeline items={ev.timeline} /></Section>}

        <p className="text-xs leading-relaxed text-slate-ink">DawnReady is a decision-support tool, not a medical device or a safety guarantee. "Go" means no configured critical risk was detected. Follow your organiser's and doctor's advice. <Link to="/" className="underline">About DawnReady</Link></p>
      </div>
    </div>
  )
}
