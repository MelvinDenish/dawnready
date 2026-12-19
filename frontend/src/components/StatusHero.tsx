import type { ReactNode } from 'react'
import type { Latest, Status } from '../lib/types'
import { meta } from '../lib/status'
import { km } from '../lib/format'

/** Fog density 0..1 from visibility in metres (log scale: 30 m → 1, 10 km → 0). */
export function fogDensity(vis?: number | null): number {
  if (vis == null) return 0.45
  const d = 1 - Math.log10(Math.max(vis, 30) / 30) / Math.log10(10000 / 30)
  return Math.max(0, Math.min(1, d))
}

/** Effective visibility: trusted ground photo beats the forecast. */
export function effectiveVisibility(latest?: Latest): { m: number | null; source: string } {
  const g = latest?.ground
  if (g && g.trusted && g.visibility_class !== 'inconclusive') {
    if (g.visibility_class === 'severely_obscured') return { m: g.lower_bound_m ?? 40, source: 'ground photo' }
    if (g.visibility_class === 'reduced') return { m: g.lower_bound_m ?? 150, source: 'ground photo' }
    if (g.visibility_class === 'clear') return { m: Math.max(g.lower_bound_m ?? 0, latest?.env.visibility_m ?? 3000), source: 'ground photo' }
  }
  return { m: latest?.env.visibility_m ?? null, source: 'forecast' }
}

interface Props {
  status: Status
  latest?: Latest
  title: string
  subtitle?: ReactNode
  aside?: ReactNode
  size?: 'lg' | 'md'
}

/**
 * The "visibility veil": a dawn horizon whose fog layers are driven by the real
 * visibility reading and whose smog tint follows the AQI estimate.
 */
export default function StatusHero({ status, latest, title, subtitle, aside, size = 'lg' }: Props) {
  const m = meta(status)
  const vis = effectiveVisibility(latest)
  const fog = fogDensity(vis.m)
  const aqi = latest?.env.aqi ?? 0
  const smog = Math.min(0.55, (aqi / 500) * 0.75)
  const sunGlow = 1 - fog * 0.85
  const h = size === 'lg' ? 'h-56 sm:h-72' : 'h-44 sm:h-52'

  return (
    <section className="relative overflow-hidden rounded-[28px] bg-ink text-white shadow-[0_30px_60px_-30px_rgba(28,33,66,.55)]"
      aria-label={`Readiness: ${m.word}`}>
      <div className={`relative ${h}`}>
        <svg className="absolute inset-0 h-full w-full" viewBox="0 0 1200 400" preserveAspectRatio="xMidYMax slice" aria-hidden>
          <defs>
            <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#141836" />
              <stop offset="0.45" stopColor="#3B3F72" />
              <stop offset="0.78" stopColor="#C9806A" />
              <stop offset="1" stopColor="#F2A33A" />
            </linearGradient>
            <radialGradient id="sun" cx="0.5" cy="0.5" r="0.5">
              <stop offset="0" stopColor="#FFE7B0" />
              <stop offset="0.35" stopColor="#FFD58A" stopOpacity="0.9" />
              <stop offset="1" stopColor="#F2A33A" stopOpacity="0" />
            </radialGradient>
            <filter id="blur-l" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="22" /></filter>
            <filter id="blur-s" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9" /></filter>
          </defs>
          <rect width="1200" height="400" fill="url(#sky)" />
          <circle cx="860" cy="300" r="150" fill="url(#sun)" opacity={sunGlow} />
          {/* far tree line */}
          <path d="M0 300 Q40 262 80 292 Q120 250 170 290 Q210 258 260 292 Q300 262 350 294 Q400 255 450 290 Q500 268 545 295 L545 400 L0 400 Z" fill="#26294D" opacity={1 - fog * 0.8} />
          <path d="M640 296 Q690 258 740 292 Q790 262 840 294 Q900 250 950 291 Q1000 266 1050 294 Q1100 255 1150 290 Q1180 270 1200 286 L1200 400 L640 400 Z" fill="#26294D" opacity={1 - fog * 0.8} />
          {/* floodlight masts */}
          {[180, 1010].map(x => (
            <g key={x} opacity={1 - fog * 0.9}>
              <rect x={x} y="160" width="7" height="160" fill="#1A1D3A" />
              <rect x={x - 26} y="146" width="60" height="22" rx="3" fill="#1A1D3A" />
              {[0, 1, 2, 3].map(i => <circle key={i} cx={x - 16 + i * 14} cy="157" r="4" fill="#FFE7B0" opacity={0.35 + fog * 0.5} />)}
            </g>
          ))}
          {/* goal posts (mid distance) */}
          <g opacity={1 - fog * 0.7} stroke="#F4F6F8" strokeWidth="6" fill="none">
            <path d="M520 330 V282 H700 V330" />
          </g>
          {/* pitch */}
          <rect x="0" y="328" width="1200" height="72" fill="#1E3B33" />
          <path d="M0 350 L1200 338" stroke="#E8EEF0" strokeWidth="3" opacity={0.55 - fog * 0.3} />
          {/* smog tint */}
          <rect width="1200" height="400" fill="#9C8770" opacity={smog} style={{ mixBlendMode: 'multiply' }} />
          {/* fog layers — opacity follows visibility */}
          <g className="fog-drift">
            <rect x="-100" y="200" width="1400" height="150" fill="#E9EDF1" filter="url(#blur-l)" opacity={0.15 + fog * 0.8} />
          </g>
          <g className="fog-drift-slow">
            <rect x="-100" y="260" width="1400" height="120" fill="#F4F6F8" filter="url(#blur-s)" opacity={0.08 + fog * 0.75} />
          </g>
          <rect width="1200" height="400" fill="#DDE3E9" opacity={fog * 0.55} />
        </svg>

        <div className="absolute inset-x-0 top-0 flex items-start justify-between gap-3 p-4 sm:gap-4 sm:p-7">
          <div className="min-w-0 drop-shadow-[0_1px_8px_rgba(20,24,54,.6)]">
            <h1 className="line-clamp-2 text-lg font-semibold leading-tight sm:text-2xl">{title}</h1>
            {subtitle && <div className="mt-1 line-clamp-3 text-[13px] leading-snug text-white/85 sm:text-sm">{subtitle}</div>}
          </div>
          {aside}
        </div>
        <div className="absolute bottom-3 right-3 max-w-[calc(100%-1.5rem)] truncate rounded-full bg-ink/55 px-3 py-1 text-[11px] text-white/90 backdrop-blur sm:right-4 sm:text-xs">
          Visibility {km(vis.m)} ({vis.source})
          {latest?.env.aqi != null && <>, AQI {latest.env.aqi}</>}
        </div>
      </div>

      <div className="relative flex flex-wrap items-end gap-x-6 gap-y-2 px-4 pb-5 pt-3 sm:px-7 sm:pb-7 sm:pt-4"
        style={{ background: m.color, color: m.ink }}>
        <div className="display settle font-extrabold leading-[0.82]" style={{ fontSize: size === 'lg' ? 'clamp(4.5rem, 13vw, 9.5rem)' : 'clamp(3.5rem, 10vw, 6.5rem)' }}>
          {m.word}
        </div>
        <div className="max-w-xl pb-1 sm:pb-3">
          <p className="text-base font-medium leading-snug sm:text-lg">{latest?.headline ?? m.long}</p>
          {latest?.score != null && (
            <p className="mt-1 text-sm opacity-85">
              Readiness {latest.score}/100, {latest.confidence} confidence
              {latest.groundStatus === 'forecast_only' && '. Forecast only — ground not verified'}
              {latest.groundStatus === 'verified' && '. Ground verified by photo'}
              {latest.groundStatus === 'unverified' && '. Participant photo (unverified)'}
            </p>
          )}
          {latest?.simulated && <p className="mt-1 inline-block rounded bg-black/15 px-2 py-0.5 text-xs font-semibold">Drill: simulated conditions</p>}
        </div>
      </div>
    </section>
  )
}
