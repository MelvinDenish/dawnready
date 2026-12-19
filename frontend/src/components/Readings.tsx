import type { EnvSummary } from '../lib/types'
import { km, num, relative } from '../lib/format'

const AQI_BANDS = ['Good', 'Satisfactory', 'Moderate', 'Poor', 'Very Poor', 'Severe']
const AQI_COL = ['#009865', '#a3c853', '#fff833', '#f29c33', '#e93f33', '#af2d24']

export default function Readings({ env, compact }: { env?: EnvSummary; compact?: boolean }) {
  if (!env) return null
  if (!env.ok) return <p className="rounded-xl bg-recheck/10 px-4 py-3 text-sm">Environmental data unavailable: {env.error ?? 'unknown error'}. DawnReady treats this as not ready.</p>
  const idx = AQI_BANDS.indexOf(env.aqiCategory ?? '')
  const items = [
    { k: 'Feels like', v: `${num(env.feels_c)}°C`, s: `Air ${num(env.temp_c)}°C` },
    { k: 'Visibility', v: km(env.visibility_m), s: 'Forecast' },
    { k: 'Humidity', v: `${num(env.rh)}%`, s: env.dew_point_c != null && env.temp_c != null ? `Dew point gap ${num(env.temp_c - env.dew_point_c, 1)}°C` : '' },
    { k: 'Wind', v: `${num(env.wind_kmh)} km/h`, s: `Gusts ${num(env.gust_kmh)} km/h` },
    { k: 'Rain', v: `${num(env.precip_mm, 1)} mm/h`, s: '' },
    { k: 'PM2.5 / PM10', v: `${num(env.pm25)} / ${num(env.pm10)}`, s: `24-h avg ${num(env.pm25_24h)} / ${num(env.pm10_24h)} µg/m³` },
  ]
  return (
    <div>
      <div className="mb-5 flex flex-wrap items-center gap-5 rounded-2xl bg-white p-4 sm:p-5">
        <div>
          <div className="display text-5xl font-bold leading-none">{env.aqi ?? '—'}</div>
          <div className="mt-1 text-sm text-slate-ink">Estimated AQI ({env.aqiDominant ?? 'PM'})</div>
        </div>
        <div className="min-w-[220px] flex-1">
          <div className="mb-1.5 font-semibold">{env.aqiCategory ?? 'Unknown'}</div>
          <div className="flex h-2.5 overflow-hidden rounded-full" aria-hidden>
            {AQI_COL.map((c, i) => <div key={c} className="flex-1" style={{ background: c, opacity: i === idx ? 1 : 0.28 }} />)}
          </div>
          <div className="mt-1.5 flex justify-between text-[11px] text-slate-ink">{AQI_BANDS.map(b => <span key={b}>{b}</span>)}</div>
        </div>
      </div>
      <dl className={`grid gap-x-6 gap-y-4 ${compact ? 'grid-cols-2' : 'grid-cols-2 sm:grid-cols-3'}`}>
        {items.map(i => (
          <div key={i.k}>
            <dt className="text-xs text-slate-ink">{i.k}</dt>
            <dd className="text-lg font-semibold">{i.v}</dd>
            {i.s && <dd className="text-xs text-slate-ink">{i.s}</dd>}
          </div>
        ))}
      </dl>
      <details className="mt-4 text-xs text-slate-ink">
        <summary className="cursor-pointer select-none">Forecast for {env.hour ? new Date(env.hour + ':00+05:30').toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: 'Asia/Kolkata' }) : 'the start'}, updated {relative(env.fetched_at)}. About this data</summary>
        <p className="mt-2 leading-relaxed">
          Weather and air quality come from Open-Meteo (CAMS), for a grid point {env.sources?.map(s => `${s.gridDistanceKm} km`).join(' / ')} from the venue.
          {' '}{env.aqiLabel}
        </p>
      </details>
      {env.simulated && <p className="mt-2 text-xs font-semibold">Values overridden by an organiser drill.</p>}
    </div>
  )
}
