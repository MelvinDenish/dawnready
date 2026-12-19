import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../lib/api'
import type { EventItem, WindowResult } from '../lib/types'
import { meta } from '../lib/status'
import { km, time } from '../lib/format'
import { Button, ErrorNote, Spinner } from './ui'

export default function DawnWindow({ ev }: { ev: EventItem }) {
  const qc = useQueryClient()
  const q = useQuery({ queryKey: ['window', ev.eventId, ev.startTime], queryFn: () => api<WindowResult>(`/events/${ev.eventId}/window`) })
  const accept = useMutation({
    mutationFn: (v: { start: string; venueIndex: number }) => {
      const venues = [...ev.venues]
      if (v.venueIndex > 0) { const [x] = venues.splice(v.venueIndex, 1); venues.unshift(x) }
      return api(`/events/${ev.eventId}`, { method: 'PATCH', body: { startTime: v.start, ...(v.venueIndex > 0 ? { venues } : {}) } })
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['event', ev.eventId] }); qc.invalidateQueries({ queryKey: ['window', ev.eventId] }) },
  })
  if (q.isLoading) return <Spinner label="Scoring every hour at every venue" />
  if (q.error) return <ErrorNote error={q.error} />
  const w = q.data!
  const best = w.best
  const changed = best && !(best.venueIndex === 0 && best.slotIndex === w.plannedIndex)
  return (
    <div>
      {w.recommendation && (
        <div className="mb-6 rounded-2xl bg-white p-5">
          <p className="text-sm text-slate-ink">Best window on {new Date(w.slots[0]).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', timeZone: 'Asia/Kolkata' })}</p>
          <p className="display mt-1 text-xl font-semibold leading-tight sm:text-2xl">{w.recommendation.split(' · ')[0]}</p>
          {w.recommendation.includes(' · ') && (
            <ul className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-sm text-slate-ink">
              {w.recommendation.split(' · ').slice(1).map(t => <li key={t}>{t}</li>)}
            </ul>
          )}
          {changed && best && w.bestStartIso && (
            <Button className="mt-4" busy={accept.isPending}
              onClick={() => accept.mutate({ start: w.bestStartIso!, venueIndex: best.venueIndex })}>
              Move start to {time(w.bestStartIso)}{best.venueIndex > 0 ? ` at ${best.venue.name}` : ''}
            </Button>
          )}
          {accept.isSuccess && <p className="mt-2 text-sm text-go">Start moved. Old schedules deleted and new EventBridge checks created.</p>}
          <ErrorNote error={accept.error} />
        </div>
      )}
      <div className="space-y-6 sm:hidden">
        {w.grid.map((row, vi) => (
          <div key={vi}>
            <p className="mb-2 font-semibold">{row.venue.name}<span className="ml-2 text-xs font-normal text-slate-ink">{vi === 0 ? 'primary' : row.venue.indoor ? 'indoor backup' : 'backup'}</span></p>
            <ol className="space-y-1.5">
              {row.slots.map((sl, si) => {
                const m = meta(sl.decision)
                const isBest = best && best.venueIndex === vi && best.slotIndex === si
                return (
                  <li key={si} className={`flex items-center gap-3 rounded-xl bg-white px-3 py-2 text-sm ${isBest ? 'ring-2 ring-ink' : ''}`}>
                    <span className="w-16 shrink-0 tabular-nums">{time(sl.time)}</span>
                    <span className="w-20 shrink-0 rounded-full px-2 py-0.5 text-center text-xs font-semibold" style={{ background: m.color, color: m.ink }}>{m.word} {sl.score ?? ''}</span>
                    <span className="truncate text-xs text-slate-ink">AQI {sl.aqi ?? '—'} · {km(sl.visibility_m)}</span>
                    {si === w.plannedIndex && vi === 0 && <span className="ml-auto shrink-0 text-[11px] font-semibold">planned</span>}
                    {isBest && !(si === w.plannedIndex && vi === 0) && <span className="ml-auto shrink-0 text-[11px] font-semibold">best</span>}
                  </li>
                )
              })}
            </ol>
          </div>
        ))}
      </div>
      <div className="hidden overflow-x-auto sm:block">
        <table className="w-full min-w-[640px] border-separate border-spacing-1 text-sm">
          <thead>
            <tr>
              <th className="w-40 text-left font-semibold">Venue</th>
              {w.slots.map((s, i) => (
                <th key={s} className={`text-center font-medium ${i === w.plannedIndex ? 'text-ink' : 'text-slate-ink'}`}>
                  {time(s)}{i === w.plannedIndex && <span className="block text-[11px] font-semibold">planned</span>}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {w.grid.map((row, vi) => (
              <tr key={vi}>
                <td className="pr-2 align-middle"><span className="font-semibold">{row.venue.name}</span>{vi === 0 && <span className="block text-xs text-slate-ink">primary</span>}</td>
                {row.slots.map((s, si) => {
                  const m = meta(s.decision)
                  const isBest = best && best.venueIndex === vi && best.slotIndex === si
                  return (
                    <td key={si} title={`${m.word} ${s.score ?? ''}\nAQI ${s.aqi ?? '—'} (${s.category ?? '—'})\nVisibility ${km(s.visibility_m)}\n${s.reasons.join('\n')}`}
                      className={`h-14 rounded-lg text-center align-middle ${isBest ? 'ring-3 ring-ink' : ''}`}
                      style={{ background: m.color, color: m.ink, opacity: s.decision === 'REASSESS' ? 0.5 : 1 }}>
                      <div className="text-xs font-semibold">{m.word}</div>
                      <div className="text-[11px] opacity-85">{s.score ?? '—'}</div>
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-3 text-xs text-slate-ink">Each slot runs the same rules engine on the hourly forecast for that venue.<span className="hidden sm:inline"> Hover a cell for AQI, visibility and reasons.</span></p>
    </div>
  )
}
