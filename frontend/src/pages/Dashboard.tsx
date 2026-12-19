import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import type { EventItem } from '../lib/types'
import { meta } from '../lib/status'
import { dateTime, relative, time } from '../lib/format'
import Shell from '../components/Shell'
import { ErrorNote, Spinner } from '../components/ui'

export default function Dashboard() {
  const q = useQuery({ queryKey: ['events'], refetchInterval: 30000, queryFn: () => api<{ events: EventItem[] }>('/events') })
  const now = Date.now()
  const events = q.data?.events ?? []
  const upcoming = events.filter(e => new Date(e.startTime).getTime() > now - 3 * 3600e3).sort((a, b) => a.startTime.localeCompare(b.startTime))
  const past = events.filter(e => !upcoming.includes(e))
  return (
    <Shell>
      <h1 className="display text-3xl font-bold sm:text-4xl">Your events</h1>
      {q.isLoading && <Spinner />}
      <ErrorNote error={q.error} />
      {q.data && !events.length && (
        <div className="mt-8 rounded-3xl bg-white p-8">
          <p className="display text-2xl font-semibold">Plan your first dawn event</p>
          <p className="mt-2 max-w-lg text-slate-ink">Add the venue, activity and start time. DawnReady schedules its own checks and keeps a live status page for your participants.</p>
          <Link to="/events/new" className="mt-5 inline-block rounded-xl bg-ink px-4 py-2.5 font-semibold text-white">Plan an event</Link>
        </div>
      )}
      <ul className="mt-8 divide-y divide-ink/10">
        {upcoming.map(e => {
          const m = meta(e.status)
          return (
            <li key={e.eventId}>
              <Link to={`/events/${e.eventId}`} className="group flex items-center gap-3 py-4 sm:gap-5 sm:py-5">
                <span className="display w-20 shrink-0 rounded-2xl py-2.5 text-center text-xl font-extrabold sm:w-28 sm:py-3 sm:text-2xl" style={{ background: m.color, color: m.ink }}>{m.word}</span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-lg font-semibold group-hover:underline">{e.name}</span>
                  <span className="block text-sm text-slate-ink">{dateTime(e.startTime)} at {e.venues?.[0]?.name}. Starts {relative(e.startTime)}.</span>
                  <span className="block text-sm text-slate-ink">{e.score != null ? `Readiness ${e.score}` : ''}{e.nextCheck && new Date(e.nextCheck).getTime() > Date.now() ? `${e.score != null ? '. ' : ''}Next check ${time(e.nextCheck)}` : ''}{e.groundStatus === 'forecast_only' ? '. Ground not verified' : e.groundStatus === 'verified' ? '. Ground verified' : ''}</span>
                </span>
              </Link>
            </li>
          )
        })}
      </ul>
      {past.length > 0 && (
        <>
          <h2 className="mt-10 text-xl font-semibold">Past</h2>
          <ul className="mt-3 space-y-2 text-sm">{past.map(e => <li key={e.eventId}><Link className="underline" to={`/events/${e.eventId}`}>{e.name}</Link> <span className="text-slate-ink">{dateTime(e.startTime)}, ended {meta(e.status).word}</span></li>)}</ul>
        </>
      )}
    </Shell>
  )
}
