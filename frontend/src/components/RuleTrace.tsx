import { CheckCircle2, CircleAlert, OctagonX, RefreshCw, Info } from 'lucide-react'
import type { RuleItem } from '../lib/types'

const ICON = {
  PASS: { I: CheckCircle2, c: 'text-go', label: 'Passed' },
  DELAY: { I: CircleAlert, c: 'text-[#B9721A]', label: 'Hold' },
  STOP: { I: OctagonX, c: 'text-stop', label: 'Stop' },
  REASSESS: { I: RefreshCw, c: 'text-recheck', label: 'Recheck' },
  INFO: { I: Info, c: 'text-slate-ink', label: 'Note' },
}
const fmt = (v: unknown) => (v == null ? '' : typeof v === 'object' ? Object.entries(v as object).map(([k, x]) => `${k} ${x}`).join(', ') : String(v))

export default function RuleTrace({ items, tech }: { items: RuleItem[]; tech?: boolean }) {
  const order = { STOP: 0, REASSESS: 1, DELAY: 2, INFO: 3, PASS: 4 }
  const sorted = [...items].sort((a, b) => order[a.effect] - order[b.effect])
  return (
    <ol className="divide-y divide-ink/8">
      {sorted.map((r, i) => {
        const m = ICON[r.effect]
        return (
          <li key={i} className="flex gap-3 py-3">
            <m.I className={`mt-0.5 h-5 w-5 shrink-0 ${m.c}`} aria-label={m.label} />
            <div className="min-w-0">
              <p className="leading-snug">{r.message}</p>
              {tech ? (
                <p className="mt-0.5 text-xs text-slate-ink">
                  {r.ruleId}{r.threshold != null && <> · limit {fmt(r.threshold)}</>}{r.observed != null && <> · observed {fmt(r.observed)}</>}
                </p>
              ) : r.threshold != null && typeof r.threshold !== 'object' && r.effect !== 'PASS' ? (
                <p className="mt-0.5 text-xs text-slate-ink">Limit for this event: {String(r.threshold).replace(/_/g, ' ')}{typeof r.threshold === 'number' && r.dimension === 'visibility' ? ' m' : ''}</p>
              ) : null}
            </div>
          </li>
        )
      })}
    </ol>
  )
}
