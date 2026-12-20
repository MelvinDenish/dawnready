import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { AlarmClock, Copy, ExternalLink, FlaskConical, MessageCircle, Printer, RefreshCw, TriangleAlert } from 'lucide-react'
import { api } from '../lib/api'
import type { Assessment, EventItem, Links, Observation, ScheduleInfo } from '../lib/types'
import { meta, triggerLabel } from '../lib/status'
import { dateTime, relative, time } from '../lib/format'
import Shell from '../components/Shell'
import StatusHero from '../components/StatusHero'
import Readings from '../components/Readings'
import RuleTrace from '../components/RuleTrace'
import Checklist from '../components/Checklist'
import Timeline from '../components/Timeline'
import DawnWindow from '../components/DawnWindow'
import Capture from '../components/Capture'
import ObservationView from '../components/Observation'
import Announcements, { waLink } from '../components/Announcements'
import AwsTrace from '../components/AwsTrace'
import Copilot from '../components/Copilot'
import HistoryChart from '../components/HistoryChart'
import { Button, ErrorNote, Section, Spinner, inputCls } from '../components/ui'
import { useTech } from '../lib/tech'
import { useAtmosphere } from '../components/Atmosphere'

const TABS = [
  ['overview', 'Overview'], ['window', 'Start window'], ['ground', 'GroundCheck'], ['announce', 'Announce'],
  ['history', 'History'], ['ask', 'Ask DawnReady'], ['aws', 'AWS trace'], ['share', 'Share & controls'],
] as const
type Tab = typeof TABS[number][0]

export default function Console() {
  const { id = '' } = useParams()
  const [tab, setTab] = useState<Tab>('overview')
  const [tech] = useTech()
  const qc = useQueryClient()
  const evq = useQuery({
    queryKey: ['event', id], refetchInterval: 15000,
    queryFn: () => api<{ event: EventItem; links: Links }>(`/events/${id}`),
  })
  useAtmosphere(evq.data?.event.status)
  const hist = useQuery({ queryKey: ['history', id, evq.data?.event.updatedAt], enabled: !!evq.data, queryFn: () => api<{ assessments: Assessment[] }>(`/events/${id}/history`) })
  const reassess = useMutation({
    mutationFn: (simulate?: Record<string, number | boolean>) => api(`/events/${id}/reassess`, { body: simulate ? { simulate } : {} }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['event', id] }),
  })

  if (evq.isLoading) return <Shell wide><Spinner label="Loading event" /></Shell>
  if (evq.error) return <Shell wide><ErrorNote error={evq.error} /></Shell>
  const { event: ev, links } = evq.data!
  const latest = ev.latest
  const a0 = hist.data?.assessments[0]
  const venue = ev.venues[0]

  return (
    <Shell wide>
      <StatusHero status={ev.status} latest={latest} title={ev.name}
        subtitle={<>{dateTime(ev.startTime)} at {venue?.name}. Starts {relative(ev.startTime)}.</>}
        aside={
          <Button variant="ghost" aria-label="Check now" className="no-print shrink-0 !bg-white/90 !px-3 sm:!px-4" busy={reassess.isPending && !reassess.variables} onClick={() => reassess.mutate(undefined)}>
            <RefreshCw className="h-4 w-4" /><span className="hidden sm:inline">Check now</span>
          </Button>
        } />
      <ErrorNote error={reassess.error} />

      {latest?.discrepancy && (
        <div className="mt-4 flex gap-3 rounded-2xl border-2 border-stop/40 bg-white p-4">
          <TriangleAlert className="mt-0.5 h-5 w-5 shrink-0 text-stop" aria-hidden />
          <div><p className="font-semibold">Forecast and ground disagree</p>
            <p className="text-sm">{latest.discrepancy.message} The ground photo takes priority for visibility.</p></div>
        </div>
      )}
      {ev.override && (
        <div className="mt-4 rounded-2xl bg-hold/20 p-4 text-sm"><strong>Organiser override</strong> on {meta(ev.override.fromStatus).word}: "{ev.override.reason}". Shown publicly on the event page.</div>
      )}

      <nav className="no-print sticky top-[57px] z-20 -mx-4 mt-6 bg-white/50 backdrop-blur-md sm:mx-0 sm:rounded-xl sm:px-1" aria-label="Event sections">
        <div className="flex gap-1 overflow-x-auto px-4 py-2 [scrollbar-width:none] sm:px-0 [&::-webkit-scrollbar]:hidden">
          {TABS.filter(([k]) => tech || k !== 'aws').map(([k, label]) => (
            <button key={k} onClick={e => { setTab(k); e.currentTarget.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'smooth' }) }} aria-current={tab === k}
              className={`whitespace-nowrap rounded-lg px-3 py-2 text-sm font-semibold ${tab === k ? 'bg-ink text-white' : 'text-ink hover:bg-ink/5'}`}>{label}</button>
          ))}
        </div>
        <div className="pointer-events-none absolute inset-y-0 right-0 w-10 bg-gradient-to-l from-white/80 to-transparent sm:hidden" aria-hidden />
      </nav>

      <div className="mt-6 space-y-10">
        {tab === 'overview' && latest && (
          <>
            <div className="grid gap-10 lg:grid-cols-[1.15fr_1fr]">
              <Section title="Why this decision"
                note={latest.advisory?.summary && !latest.advisory.summary.startsWith(latest.headline) ? latest.advisory.summary : undefined}>
                {a0 ? <RuleTrace items={a0.ruleTrace} tech={tech} /> : (
                  <ul className="space-y-2">{latest.reasons.map(r => <li key={r}>{r}</li>)}</ul>
                )}
                {latest.adjustments?.length ? <p className="mt-3 text-xs text-slate-ink">Limits adjusted for this event: {latest.adjustments.map(a => a.split(' → ')[0]).join('; ')}.</p> : null}
              </Section>
              <Section title="Conditions at the start time">
                <Readings env={latest.env} compact />
              </Section>
            </div>
            <div className="grid gap-10 md:grid-cols-2">
              <Section title="Organiser checklist"><Checklist items={latest.advisory?.organizerChecklist} /></Section>
              <Section title="What participants are told">
                <Checklist items={latest.advisory?.participantChecklist} />
                {latest.advisory?.sensitiveNote && <p className="mt-4 rounded-xl bg-white p-3 text-sm"><strong>Sensitive groups:</strong> {latest.advisory.sensitiveNote}</p>}
              </Section>
            </div>
            <Schedules ev={ev} tech={tech} />
            <Section title="Activity" note="Everything DawnReady did for this event, newest first.">
              <ul className="space-y-2 text-sm">
                {(ev.feed ?? []).slice(0, 14).map((f, i) => (
                  <li key={i} className="flex gap-3"><span className="w-20 shrink-0 tabular-nums text-slate-ink">{time(f.at)}</span><span>{f.text}</span></li>
                ))}
              </ul>
            </Section>
          </>
        )}
        {tab === 'window' && <Section title="Best start window" note="Hourly readiness from 4 AM to 11 AM at every venue, using the forecast."><DawnWindow ev={ev} /></Section>}
        {tab === 'ground' && <GroundTab ev={ev} tech={tech} />}
        {tab === 'announce' && <Section title="Announcements" note="Drafted in English, Hindi and Tamil. Sent automatically by email whenever the status changes; send to WhatsApp groups with one tap."><Announcements ev={ev} /></Section>}
        {tab === 'history' && (
          <Section title="How the morning evolved" note="Every assessment is kept, never overwritten.">
            <HistoryChart items={hist.data?.assessments ?? []} />
            <div className="mt-6"><Timeline items={(hist.data?.assessments ?? []).map(a => ({ at: a.at, decision: a.decision, score: a.score, trigger: a.trigger, simulated: a.simulated }))} /></div>
            <Link to={`/events/${id}/report`} className="mt-6 inline-block font-semibold underline">Open the post-event report</Link>
          </Section>
        )}
        {tab === 'ask' && <Section title="Ask DawnReady" note="Thinking of moving the start, changing the format or who should sit out? Ask like you'd ask a colleague. Answers are based on this morning's forecast for your venue."><Copilot eventId={id} /></Section>}
        {tab === 'aws' && tech && (
          <Section title="AWS trace for the latest check" note="What ran, where, and how long it took.">
            <AwsTrace a={a0} />
            <p className="mt-4 text-sm text-slate-ink">Pending EventBridge schedules and CloudWatch dashboard <code>dawnready-ops</code> show the same pipeline from the AWS side.</p>
          </Section>
        )}
        {tab === 'share' && <ShareTab ev={ev} links={links} onDrill={s => reassess.mutate(s)} drillBusy={reassess.isPending} />}
      </div>
    </Shell>
  )
}

function Schedules({ ev, tech }: { ev: EventItem; tech: boolean }) {
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['schedules', ev.eventId, ev.updatedAt], queryFn: () => api<{ schedules: ScheduleInfo[] }>(`/events/${ev.eventId}/schedules`) })
  const test = useMutation({
    mutationFn: () => api(`/events/${ev.eventId}/test-schedule`, { body: { minutes: 2 } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['schedules', ev.eventId] }),
  })
  return (
    <Section title="Automatic checks" note="DawnReady checks again at each of these times on its own. A Hold or Recheck adds extra checks every 30 minutes before the start."
      action={tech ? <Button variant="ghost" onClick={() => test.mutate()} busy={test.isPending}><AlarmClock className="h-4 w-4" />Run a scheduled check in 2 min</Button> : undefined}>
      {q.data?.schedules.length ? (
        <ol className="space-y-2">
          {q.data.schedules.map(s => (
            <li key={s.name} className="flex flex-wrap items-baseline gap-x-3 text-sm">
              <span className="w-24 shrink-0 font-semibold tabular-nums">{time(s.at)}</span>
              <span>{(s.label ?? triggerLabel(s.trigger ?? '')).replace(/ — (DELAY|STOP|REASSESS)$/, '').replace('Auto-reassess', 'Automatic recheck')}</span>
              <span className="text-slate-ink">{relative(s.at)}</span>
            </li>
          ))}
        </ol>
      ) : <p className="text-sm text-slate-ink">No pending checks. {ev.nextCheck ? `Next: ${time(ev.nextCheck)}` : ''}</p>}
      <ErrorNote error={test.error} />
    </Section>
  )
}

function GroundTab({ ev, tech }: { ev: EventItem; tech: boolean }) {
  const qc = useQueryClient()
  const obs = useQuery({ queryKey: ['obs', ev.eventId, ev.updatedAt], queryFn: () => api<{ observations: Observation[] }>(`/events/${ev.eventId}/observations`) })
  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <Section title="Check the ground" note="Optional. A photo from the venue raises confidence and catches fog the forecast missed.">
        <Capture eventId={ev.eventId} mode="organiser" showRaw={tech} onDone={() => { qc.invalidateQueries({ queryKey: ['event', ev.eventId] }); qc.invalidateQueries({ queryKey: ['obs', ev.eventId] }) }} />
        <p className="mt-4 text-sm text-slate-ink">No one at the venue? DawnReady still decides from the forecast and labels the result "forecast only". <Link to="/kit" className="underline">Print the marker kit</Link> for metre-level readings.</p>
      </Section>
      <Section title="Recent photos">
        <div className="space-y-4">
          {obs.data?.observations.filter(o => o.status !== 'uploading').map(o => <ObservationView key={o.obsId} o={o} showRaw={tech} />)}
          {obs.data && !obs.data.observations.length && <p className="text-sm text-slate-ink">No photos yet.</p>}
        </div>
      </Section>
    </div>
  )
}

function ShareTab({ ev, links, onDrill, drillBusy }: { ev: EventItem; links: Links; onDrill: (s: Record<string, number | boolean>) => void; drillBusy: boolean }) {
  const qc = useQueryClient()
  const [reason, setReason] = useState('')
  const [ack, setAck] = useState(false)
  const ov = useMutation({
    mutationFn: () => api(`/events/${ev.eventId}/override`, { body: { reason, acknowledgeStop: ack } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['event', ev.eventId] }),
  })
  const clear = useMutation({ mutationFn: () => api(`/events/${ev.eventId}/override`, { method: 'DELETE' }), onSuccess: () => qc.invalidateQueries({ queryKey: ['event', ev.eventId] }) })
  const cancel = useMutation({ mutationFn: () => api(`/events/${ev.eventId}`, { method: 'DELETE' }), onSuccess: () => qc.invalidateQueries({ queryKey: ['event', ev.eventId] }) })
  const copy = (t: string) => navigator.clipboard.writeText(t)
  const share = `${ev.name}: live readiness status for the ${time(ev.startTime)} start. Check before you leave home: ${links.public}`
  return (
    <div className="grid gap-10 lg:grid-cols-2">
      <Section title="Links">
        <dl className="space-y-4 text-sm">
          {[['Public status page', links.public, 'For participants. Share it everywhere.'], ['Trusted reporter link', links.reporter, 'For a coach or marshal at the venue. Their photos count as verified.']].map(([k, v, n]) => (
            <div key={k}>
              <dt className="font-semibold">{k}</dt><dd className="text-slate-ink">{n}</dd>
              <dd className="mt-1 flex gap-2"><input readOnly value={v} className={`${inputCls} text-xs`} aria-label={k} />
                <Button variant="ghost" onClick={() => copy(v)} aria-label={`Copy ${k}`}><Copy className="h-4 w-4" /></Button></dd>
            </div>
          ))}
        </dl>
        <div className="mt-5 flex flex-wrap gap-2">
          <a href={waLink(share)} target="_blank" rel="noreferrer" className="inline-flex items-center gap-2 rounded-xl bg-[#1FA855] px-4 py-2.5 text-sm font-semibold text-white"><MessageCircle className="h-4 w-4" />Share on WhatsApp</a>
          <a href={`/e/${ev.eventId}`} target="_blank" className="inline-flex items-center gap-2 rounded-xl border border-ink/20 bg-white px-4 py-2.5 text-sm font-semibold"><ExternalLink className="h-4 w-4" />Open public page</a>
          <a href={`/e/${ev.eventId}/poster`} target="_blank" className="inline-flex items-center gap-2 rounded-xl border border-ink/20 bg-white px-4 py-2.5 text-sm font-semibold"><Printer className="h-4 w-4" />QR poster</a>
        </div>
      </Section>
      <Subscribers eventId={ev.eventId} />
      <Section title="Override" note="You can proceed against a Hold with a written reason. It is logged and shown publicly. A Stop needs an explicit public acknowledgement.">
        {ev.override ? (
          <div className="space-y-3 text-sm"><p>Active override: "{ev.override.reason}"</p><Button variant="ghost" onClick={() => clear.mutate()} busy={clear.isPending}>Withdraw override</Button></div>
        ) : (
          <div className="space-y-3">
            <textarea className={`${inputCls} min-h-24`} placeholder="Reason, e.g. 'Moved to the covered court; indoor air checked'" value={reason} onChange={e => setReason(e.target.value)} />
            {ev.status === 'STOP' && <label className="flex gap-2 text-sm"><input type="checkbox" checked={ack} onChange={e => setAck(e.target.checked)} />I understand this overrides a Stop and will be shown to all participants.</label>}
            <Button variant="ghost" disabled={reason.trim().length < 10 || !['DELAY', 'STOP'].includes(ev.status)} onClick={() => ov.mutate()} busy={ov.isPending}>Record override</Button>
            <ErrorNote error={ov.error} />
          </div>
        )}
      </Section>
      <Section title="Drill mode" note="Rehearse your response with simulated conditions. Drill checks are labelled everywhere, including the public page.">
        <div className="flex flex-wrap gap-2">
          <Button variant="ghost" busy={drillBusy} onClick={() => onDrill({ visibility_m: 80, rh: 99, temp_c: 8, dew_point_c: 7.8 })}><FlaskConical className="h-4 w-4" />Dense fog (80 m)</Button>
          <Button variant="ghost" busy={drillBusy} onClick={() => onDrill({ pm25: 260, pm10: 380 })}><FlaskConical className="h-4 w-4" />Severe smog</Button>
          <Button variant="ghost" busy={drillBusy} onClick={() => onDrill({ data_outage: true })}><FlaskConical className="h-4 w-4" />Data outage</Button>
        </div>
      </Section>
      <TechToggle />
      <Section title="Cancel event">
        <Button variant="danger" disabled={ev.status === 'CANCELLED'} busy={cancel.isPending} onClick={() => { if (confirm('Cancel this event? Participants will be notified.')) cancel.mutate() }}>Cancel event and notify</Button>
      </Section>
    </div>
  )
}


function Subscribers({ eventId }: { eventId: string }) {
  const qc = useQueryClient()
  const [emails, setEmails] = useState('')
  const q = useQuery({ queryKey: ['subs', eventId], refetchInterval: 20000,
    queryFn: () => api<{ subscribers: { email: string; status: string }[]; confirmed: number; pending: number }>(`/events/${eventId}/subscribers`) })
  const add = useMutation({
    mutationFn: () => api<{ invited: number; alreadySubscribed: number }>(`/events/${eventId}/subscribers`, { body: { emails } }),
    onSuccess: () => { setEmails(''); qc.invalidateQueries({ queryKey: ['subs', eventId] }) },
  })
  return (
    <Section title="Email alerts" note="Everyone here gets an email whenever the status changes. Each person must click Confirm once in the email from AWS Notifications; participants can also subscribe themselves on the public page.">
      {q.data && <p className="mb-3 text-sm"><strong>{q.data.confirmed}</strong> confirmed, <strong>{q.data.pending}</strong> waiting for confirmation</p>}
      {q.data?.subscribers.length ? (
        <ul className="mb-4 max-h-40 space-y-1 overflow-auto text-sm">
          {q.data.subscribers.map((x, i) => <li key={i} className="flex justify-between gap-3"><span>{x.email}</span><span className={x.status === 'confirmed' ? 'text-go' : 'text-slate-ink'}>{x.status}</span></li>)}
        </ul>
      ) : null}
      <textarea className={`${inputCls} min-h-20`} placeholder="Paste participant emails, separated by commas or new lines" value={emails} onChange={e => setEmails(e.target.value)} />
      <Button className="mt-2" variant="ghost" busy={add.isPending} disabled={!emails.trim()} onClick={() => add.mutate()}>Send invitations</Button>
      {add.isSuccess && <p className="mt-2 text-sm text-go">Invited {add.data.invited}{add.data.alreadySubscribed ? `; ${add.data.alreadySubscribed} were already on the list` : ''}. They must confirm the email from AWS Notifications.</p>}
      <ErrorNote error={add.error} />
    </Section>
  )
}


function TechToggle() {
  const [tech, setTech] = useTech()
  return (
    <Section title="Technical details" note="For demos and troubleshooting. Adds the AWS trace tab, rule codes, raw image-analysis labels and a test-check button.">
      <label className="flex items-center gap-3 text-sm">
        <input type="checkbox" checked={tech} onChange={e => setTech(e.target.checked)} />
        Show technical details on this device
      </label>
    </Section>
  )
}
