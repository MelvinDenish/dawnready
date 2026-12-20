import { useParams, Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { api } from '../lib/api'
import { meta, triggerLabel } from '../lib/status'
import { km, time } from '../lib/format'
import Shell from '../components/Shell'
import { Button, ErrorNote, Spinner } from '../components/ui'

interface ReportData {
  name: string; narrative: string; narrativeSource: string; photos: number
  statusChanges: { at: string; decision: string; trigger: string; reason: string }[]
  assessments: { at: string; trigger: string; decision: string; score: number | null; aqi?: number; visibility_m?: number; pm25?: number; simulated?: boolean }[]
}

export default function Report() {
  const { id = '' } = useParams()
  const q = useQuery({ queryKey: ['report', id], queryFn: () => api<ReportData>(`/events/${id}/report`) })
  return (
    <Shell>
      {q.isLoading && <Spinner label="Compiling the report" />}
      <ErrorNote error={q.error} />
      {q.data && (
        <article>
          <div className="no-print mb-4 flex gap-3"><Link to={`/events/${id}`} className="underline">Back to event</Link><Button variant="ghost" onClick={() => print()}>Print or save as PDF</Button></div>
          <h1 className="display text-3xl font-bold sm:text-4xl">{q.data.name}: readiness report</h1>
          <p className="mt-4 max-w-2xl text-lg leading-relaxed">{q.data.narrative}</p>
          <p className="mt-1 text-xs text-slate-ink">Summary written {q.data.narrativeSource.startsWith('bedrock') ? 'with AI' : 'by DawnReady'} from this event’s check history.</p>
          <h2 className="mt-8 text-xl font-semibold">Status changes</h2>
          <ol className="mt-3 space-y-2">{q.data.statusChanges.map((c, i) => <li key={i}><strong>{time(c.at)}</strong> → {meta(c.decision).word} ({triggerLabel(c.trigger)}). {c.reason}</li>)}</ol>
          <h2 className="mt-8 text-xl font-semibold">All checks</h2>
          <table className="mt-3 w-full text-sm">
            <thead><tr className="text-left text-slate-ink"><th className="py-1">Time</th><th>Trigger</th><th>Decision</th><th>Score</th><th>AQI</th><th>PM2.5</th><th>Visibility</th></tr></thead>
            <tbody>{q.data.assessments.map((a, i) => (
              <tr key={i} className="border-t border-ink/10"><td className="py-1.5">{time(a.at)}</td><td>{triggerLabel(a.trigger)}{a.simulated ? ' (drill)' : ''}</td><td>{meta(a.decision).word}</td><td>{a.score ?? '—'}</td><td>{a.aqi ?? '—'}</td><td>{a.pm25 ?? '—'}</td><td>{km(a.visibility_m)}</td></tr>
            ))}</tbody>
          </table>
        </article>
      )}
    </Shell>
  )
}
