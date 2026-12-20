import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Plus, X } from 'lucide-react'
import { api } from '../lib/api'
import type { EventItem, ProfileInfo, Venue } from '../lib/types'
import { istLocalToIso, isoToIstLocal } from '../lib/format'
import Shell from '../components/Shell'
import MapPicker from '../components/MapPicker'
import { Button, ErrorNote, Field, inputCls } from '../components/ui'

const STEPS = ['Basics', 'Activity', 'Venues', 'Participants'] as const

function tomorrowSix() {
  const d = new Date(Date.now() + 330 * 60000 + 86400000)
  return `${d.toISOString().slice(0, 10)}T06:00`
}

export default function NewEvent() {
  const nav = useNavigate()
  const [step, setStep] = useState(0)
  const [name, setName] = useState('')
  const [start, setStart] = useState(tomorrowSix())
  const [duration, setDuration] = useState(90)
  const [activity, setActivity] = useState('football')
  const [intensity, setIntensity] = useState<string | null>(null)
  const [venues, setVenues] = useState<Venue[]>([{ name: '', lat: 0, lon: 0 }])
  const [active, setActive] = useState(0)
  const [headcount, setHeadcount] = useState(40)
  const [sensitive, setSensitive] = useState(false)
  const [notifyMe, setNotifyMe] = useState(true)
  const profiles = useQuery({ queryKey: ['profiles'], queryFn: () => api<{ profiles: ProfileInfo[] }>('/public/profiles') })
  const prof = profiles.data?.profiles.find(p => p.id === activity)

  const create = useMutation({
    mutationFn: () => api<{ event: EventItem }>('/events', {
      body: { name, activity, intensity: intensity ?? prof?.default_intensity, startTime: istLocalToIso(start), durationMin: duration,
        headcount, sensitive, notifyMe, venues: venues.filter(v => v.lat) },
    }),
    onSuccess: r => nav(`/events/${r.event.eventId}?created=1`),
  })

  const valid = useMemo(() => [
    name.trim().length >= 3 && !!start,
    !!activity,
    venues[0]?.lat !== 0 && venues.every(v => v.lat === 0 || v.name.trim()),
    headcount > 0,
  ], [name, start, activity, venues, headcount])

  const setVenue = (i: number, v: Partial<Venue>) => setVenues(vs => vs.map((x, j) => (j === i ? { ...x, ...v } : x)))

  return (
    <Shell>
      <h1 className="display text-3xl font-bold sm:text-4xl">Plan a dawn event</h1>
      <div className="mt-5 sm:hidden" aria-hidden>
        <p className="text-sm font-semibold">Step {step + 1} of 4: {STEPS[step]}</p>
        <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-ink/10"><div className="h-full rounded-full bg-ink transition-all" style={{ width: `${(step + 1) * 25}%` }} /></div>
      </div>
      <ol className="mt-6 hidden flex-wrap gap-2 text-sm sm:flex" aria-label="Steps">
        {STEPS.map((s, i) => (
          <li key={s}><button type="button" disabled={i > step && !valid.slice(0, i).every(Boolean)} onClick={() => setStep(i)}
            className={`rounded-full px-3.5 py-1.5 font-semibold ${i === step ? 'bg-ink text-white' : i < step ? 'bg-white text-ink' : 'text-slate-ink'}`}
            aria-current={i === step ? 'step' : undefined}>{i + 1}. {s}</button></li>
        ))}
      </ol>

      <div className="mt-8 max-w-3xl">
        {step === 0 && (
          <div className="grid gap-5 sm:grid-cols-2">
            <div className="sm:col-span-2"><Field label="Event name"><input className={inputCls} value={name} onChange={e => setName(e.target.value)} placeholder="Inter-college football, semi-finals" maxLength={80} /></Field></div>
            <Field label="Start (IST)" hint="Within the next 4 days (how far the air-quality forecast reaches). DawnReady checks 3 h, 60 min and 30 min before, and at the start."><input className={inputCls} type="datetime-local" value={start} min={isoToIstLocal(new Date().toISOString())} max={isoToIstLocal(new Date(Date.now() + 4 * 86400000).toISOString())} onChange={e => setStart(e.target.value)} /></Field>
            <Field label="Duration (minutes)"><input className={inputCls} type="number" min={15} max={600} value={duration} onChange={e => setDuration(+e.target.value)} /></Field>
          </div>
        )}

        {step === 1 && (
          <div>
            <div className="grid gap-2 sm:grid-cols-2">
              {profiles.data?.profiles.map(p => (
                <button type="button" key={p.id} onClick={() => { setActivity(p.id); setIntensity(null) }}
                  className={`rounded-2xl border-2 p-4 text-left transition ${activity === p.id ? 'border-ink bg-white' : 'border-transparent bg-white/60 hover:bg-white'}`}>
                  <span className="text-2xl" aria-hidden>{p.emoji}</span>
                  <span className="ml-2 font-semibold">{p.label}</span>
                  <span className="mt-1 block text-sm text-slate-ink">{p.why}</span>
                </button>
              ))}
            </div>
            {prof && (
              <div className="mt-6 rounded-2xl bg-white p-5">
                <p className="font-semibold">Intensity</p>
                <div className="mt-2 flex gap-2">
                  {['low', 'moderate', 'high'].map(l => (
                    <button type="button" key={l} onClick={() => setIntensity(l)}
                      className={`rounded-lg px-3 py-1.5 text-sm font-semibold capitalize ${(intensity ?? prof.default_intensity) === l ? 'bg-ink text-white' : 'border border-ink/15'}`}>{l}</button>
                  ))}
                </div>
                <p className="mt-4 text-sm text-slate-ink">Default limits for {prof.label.toLowerCase()}: hold below {prof.vis_delay_m} m visibility, stop below {prof.vis_stop_m} m; hold at {prof.aqi_delay} air, stop at {prof.aqi_stop}. Higher intensity and sensitive groups make these stricter.</p>
              </div>
            )}
          </div>
        )}

        {step === 2 && (
          <div className="space-y-5">
            <div className="flex flex-wrap gap-2">
              {venues.map((_v, i) => (
                <span key={i} className={`inline-flex items-center gap-1 rounded-full ${i === active ? 'bg-ink text-white' : 'bg-white'}`}>
                  <button type="button" className="px-3 py-1.5 text-sm font-semibold" onClick={() => setActive(i)}>{i === 0 ? 'Primary venue' : `Backup ${i}`}</button>
                  {i > 0 && <button type="button" aria-label="Remove backup venue" className="pr-2" onClick={() => { setVenues(vs => vs.filter((_, j) => j !== i)); setActive(0) }}><X className="h-4 w-4" /></button>}
                </span>
              ))}
              {venues.length < 3 && <Button variant="quiet" onClick={() => { setVenues(vs => [...vs, { name: '', lat: 0, lon: 0 }]); setActive(venues.length) }}><Plus className="h-4 w-4" />Add a backup venue</Button>}
            </div>
            <Field label="Venue name"><input className={inputCls} value={venues[active]?.name ?? ''} onChange={e => setVenue(active, { name: e.target.value })} placeholder="e.g. College main ground" /></Field>
            <MapPicker venues={venues} active={active} onChange={v => setVenue(active, { lat: v.lat, lon: v.lon, name: venues[active].name || v.name })} />
            {venues[active]?.lat ? <p className="text-sm text-slate-ink">Pinned at {venues[active].lat.toFixed(4)}, {venues[active].lon.toFixed(4)}. Click the map to adjust.</p> : <p className="text-sm text-slate-ink">Search or pick a preset, then click the exact ground.</p>}
            <label className="flex gap-2 text-sm"><input type="checkbox" checked={!!venues[active]?.indoor} onChange={e => setVenue(active, { indoor: e.target.checked })} />This venue is indoors or covered</label>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-6">
            <Field label="Expected participants"><input className={`${inputCls} max-w-40`} type="number" min={1} value={headcount} onChange={e => setHeadcount(+e.target.value)} /></Field>
            <label className="flex gap-3 rounded-2xl bg-white p-5">
              <input type="checkbox" className="mt-1" checked={sensitive} onChange={e => setSensitive(e.target.checked)} />
              <span><span className="font-semibold">Sensitive-group mode</span>
                <span className="block text-sm text-slate-ink">Turn on if children, older adults or people with asthma or heart and lung conditions are taking part. Air-quality and visibility limits become one step stricter.</span></span>
            </label>
            <label className="flex gap-3 rounded-2xl bg-white p-5">
              <input type="checkbox" className="mt-1" checked={notifyMe} onChange={e => setNotifyMe(e.target.checked)} />
              <span><span className="font-semibold">Email me when the status changes</span>
                <span className="block text-sm text-slate-ink">You’ll get a one-time “Subscription confirmation” email from AWS Notifications at your sign-in address; click Confirm to start receiving alerts. You can add participants' emails after creating the event.</span></span>
            </label>
            <div className="rounded-2xl bg-white p-5 text-sm">
              <p className="font-semibold">Ready to create</p>
              <p className="mt-1 text-slate-ink">{name} · {prof?.label} · {venues.filter(v => v.lat).length} venue(s) · {start.replace('T', ' ')} IST</p>
              <p className="mt-2 text-slate-ink">Creating the event runs a first check right away and schedules the rest automatically.</p>
            </div>
            <ErrorNote error={create.error} />
          </div>
        )}

        <div className="sticky bottom-0 -mx-4 mt-8 flex gap-2 border-t border-white/60 bg-white/70 px-4 py-3 backdrop-blur-md sm:static sm:mx-0 sm:border-0 sm:bg-transparent sm:px-0 sm:py-0">
          {step > 0 && <Button variant="ghost" onClick={() => setStep(step - 1)}>Back</Button>}
          {step < 3 ? <Button disabled={!valid[step]} onClick={() => setStep(step + 1)}>Continue</Button>
            : <Button disabled={!valid.every(Boolean)} busy={create.isPending} onClick={() => create.mutate()}>Create event and run first check</Button>}
        </div>
      </div>
    </Shell>
  )
}
