import type { Observation } from '../lib/types'
import { VIS_LABEL, meta } from '../lib/status'
import { relative } from '../lib/format'

const CLASS_COLOR: Record<string, string> = { clear: '#17915A', reduced: '#F2A33A', severely_obscured: '#CF2E3E', inconclusive: '#64748B' }

export default function ObservationView({ o, showRaw }: { o: Observation; showRaw?: boolean }) {
  const col = CLASS_COLOR[o.visibility_class ?? 'inconclusive']
  return (
    <figure className="overflow-hidden rounded-2xl bg-white">
      {o.photoUrl && (
        <div className="relative">
          <img src={o.photoUrl} alt="Ground photo from the venue" className="block w-full" />
          {o.markers?.map(mk => mk.box && (
            <div key={mk.distance_m} className="absolute rounded border-[3px] border-go"
              style={{ left: `${mk.box.Left * 100}%`, top: `${mk.box.Top * 100}%`, width: `${mk.box.Width * 100}%`, height: `${mk.box.Height * 100}%` }}>
              <span className="absolute -top-6 left-0 whitespace-nowrap rounded bg-go px-1.5 py-0.5 text-[11px] font-semibold text-white">DR-{mk.distance_m} read</span>
            </div>
          ))}
        </div>
      )}
      <figcaption className="p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full px-2.5 py-0.5 text-sm font-semibold text-white" style={{ background: col }}>
            {o.status === 'analysed' ? VIS_LABEL[o.visibility_class ?? 'inconclusive'] : o.status === 'uploading' ? 'Analysing…' : 'Failed'}
          </span>
          {o.lower_bound_m && <span className="text-sm font-semibold">Visibility at least {o.lower_bound_m} m</span>}
          <span className="text-sm text-slate-ink">{o.confidence} confidence, from {o.trusted ? (o.uploaderRole === 'organiser' ? 'the organiser' : 'a trusted reporter') : 'a participant (unverified)'}, {relative(o.at)}</span>
          {o.decision && <span className="ml-auto text-sm">Event status became <strong style={{ color: meta(o.decision).color === '#F2A33A' ? '#B9721A' : meta(o.decision).color }}>{meta(o.decision).word}</strong></span>}
        </div>
        {o.evidence && <ul className="mt-3 space-y-1 text-sm">{o.evidence.map(e => <li key={e}>{e}</li>)}</ul>}
        {showRaw && o.labels && (
          <p className="mt-3 text-xs text-slate-ink">Rekognition labels: {o.labels.slice(0, 10).map(l => `${l.name} ${Math.round(l.confidence)}%`).join(', ')}
            {o.quality && <> · brightness {Math.round(o.quality.brightness ?? 0)}, sharpness {Math.round(o.quality.sharpness ?? 0)}, contrast {Math.round(o.quality.contrast ?? 0)}</>}
            {o.rekognitionMs && <> · {o.rekognitionMs} ms</>}</p>
        )}
      </figcaption>
    </figure>
  )
}
