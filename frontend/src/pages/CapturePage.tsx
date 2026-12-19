import { useParams, useSearchParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import type { EventItem } from '../lib/types'
import { dateTime } from '../lib/format'
import Capture from '../components/Capture'
import { Logo } from '../components/Shell'
import { StatusPill, Spinner } from '../components/ui'
import { useAtmosphere } from '../components/Atmosphere'

export default function CapturePage() {
  const { id = '' } = useParams()
  const [sp] = useSearchParams()
  const token = sp.get('t') ?? undefined
  const q = useQuery({ queryKey: ['public', id], queryFn: () => api<{ event: EventItem }>(`/public/events/${id}`) })
  useAtmosphere(q.data?.event.status)
  return (
    <div className="mx-auto max-w-xl px-4 py-5">
      <Logo />
      {q.isLoading ? <Spinner /> : q.data && (
        <>
          <h1 className="display mt-6 text-3xl font-bold">GroundCheck</h1>
          <p className="mt-1 text-slate-ink">{q.data.event.name}, {dateTime(q.data.event.startTime)}</p>
          <p className="mt-2 flex items-center gap-2 text-sm">Current status <StatusPill status={q.data.event.status} small /></p>
          <p className="mt-4 rounded-xl bg-white p-3 text-sm">{token ? 'You opened the organiser’s reporter link. If the link is current, your photo counts as verified ground evidence; the result below shows how it was treated.' : 'Your photo will be marked as a participant photo (unverified).'}</p>
          <div className="mt-6"><Capture eventId={id} mode={token ? 'reporter' : 'participant'} token={token} /></div>
          <Link to={`/e/${id}`} className="mt-8 inline-block font-semibold underline">See the event status page</Link>
        </>
      )}
    </div>
  )
}
