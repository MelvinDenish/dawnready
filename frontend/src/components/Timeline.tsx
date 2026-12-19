import { meta, triggerLabel } from '../lib/status'
import { time } from '../lib/format'
import type { Decision } from '../lib/types'

interface Item { at: string; decision: Decision; score: number | null; trigger: string; simulated?: boolean }

const SIMPLE = (t: string) => t.startsWith('scheduled') ? 'Automatic check' : t === 'groundcheck' ? 'Ground photo' : t === 'crowd' ? 'Crowd reports' : t === 'simulation' ? 'Drill' : 'Organiser check'

export default function Timeline({ items, simple }: { items: Item[]; simple?: boolean }) {
  if (!items.length) return <p className="text-sm text-slate-ink">No checks yet.</p>
  const asc = [...items].reverse()
  return (
    <div>
      <div className="flex h-3 overflow-hidden rounded-full" aria-hidden>
        {asc.map((a, i) => <div key={i} className="flex-1" style={{ background: meta(a.decision).color, opacity: a.simulated ? 0.45 : 1 }} />)}
      </div>
      <ol className="mt-4 space-y-2.5">
        {items.slice(0, 12).map((a, i) => (
          <li key={i} className="flex items-center gap-3 text-sm">
            <span className="w-16 shrink-0 tabular-nums text-slate-ink">{time(a.at)}</span>
            <span className="h-2.5 w-2.5 shrink-0 rounded-full" style={{ background: meta(a.decision).color }} />
            <span className="font-semibold">{meta(a.decision).word}</span>
            {a.score != null && <span className="text-slate-ink">{a.score}</span>}
            <span className="truncate text-slate-ink">{simple ? SIMPLE(a.trigger) : triggerLabel(a.trigger)}{a.simulated && a.trigger !== 'simulation' ? ' (drill)' : ''}</span>
          </li>
        ))}
      </ol>
    </div>
  )
}
