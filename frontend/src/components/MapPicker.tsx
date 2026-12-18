import { useEffect, useState } from 'react'
import { MapContainer, TileLayer, CircleMarker, Tooltip, useMap, useMapEvents } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import { Search } from 'lucide-react'
import type { Venue } from '../lib/types'
import { inputCls } from './ui'

interface Hit { name: string; latitude: number; longitude: number; admin1?: string; country?: string }

function Clicker({ onPick }: { onPick: (lat: number, lon: number) => void }) {
  useMapEvents({ click: e => onPick(e.latlng.lat, e.latlng.lng) })
  return null
}
function Fly({ to }: { to?: [number, number] }) {
  const map = useMap()
  useEffect(() => { if (to) map.flyTo(to, 13, { duration: 0.6 }) }, [to?.[0], to?.[1]])  // eslint-disable-line react-hooks/exhaustive-deps
  return null
}

export const PRESETS: Venue[] = [
  { name: 'Jawaharlal Nehru Stadium, Delhi', lat: 28.5828, lon: 77.2344 },
  { name: 'Major Dhyan Chand National Stadium, Delhi', lat: 28.6125, lon: 77.2373 },
  { name: 'Lodhi Garden, Delhi', lat: 28.5931, lon: 77.2197 },
  { name: 'Marina Beach, Chennai', lat: 13.05, lon: 80.2824 },
  { name: 'Cubbon Park, Bengaluru', lat: 12.9763, lon: 77.5929 },
  { name: 'Marine Drive, Mumbai', lat: 18.9438, lon: 72.8231 },
]

export default function MapPicker({ venues, active, onChange }: { venues: Venue[]; active: number; onChange: (v: Venue) => void }) {
  const [q, setQ] = useState('')
  const [hits, setHits] = useState<Hit[]>([])
  const cur = venues[active]
  const [fly, setFly] = useState<[number, number] | undefined>(cur ? [cur.lat, cur.lon] : undefined)

  useEffect(() => {
    if (q.trim().length < 3) { setHits([]); return }
    const t = setTimeout(async () => {
      try {
        const r = await fetch(`https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(q)}&count=6&language=en&countryCode=IN`)
        const j = await r.json()
        setHits(j.results ?? [])
      } catch { setHits([]) }
    }, 300)
    return () => clearTimeout(t)
  }, [q])

  const pick = (v: Venue) => { onChange(v); setFly([v.lat, v.lon]); setHits([]); setQ('') }
  return (
    <div className="space-y-3">
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-ink" aria-hidden />
        <input className={`${inputCls} pl-9`} value={q} onChange={e => setQ(e.target.value)} placeholder="Search a city or area, then click the exact ground on the map" aria-label="Search location" />
        {hits.length > 0 && (
          <ul className="absolute z-[1000] mt-1 w-full overflow-hidden rounded-xl border border-ink/10 bg-white shadow-lg">
            {hits.map(h => (
              <li key={`${h.latitude},${h.longitude}`}>
                <button type="button" className="w-full px-4 py-2 text-left text-sm hover:bg-fog" onClick={() => pick({ name: `${h.name}${h.admin1 ? `, ${h.admin1}` : ''}`, lat: h.latitude, lon: h.longitude })}>
                  {h.name}<span className="text-slate-ink">{h.admin1 ? `, ${h.admin1}` : ''}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="flex flex-wrap gap-1.5">
        {PRESETS.map(p => <button type="button" key={p.name} onClick={() => pick(p)} className="rounded-full border border-ink/15 bg-white px-2.5 py-1 text-xs hover:border-ink/40">{p.name}</button>)}
      </div>
      <div className="h-72 overflow-hidden rounded-2xl">
        <MapContainer center={cur ? [cur.lat, cur.lon] : [22.5, 79]} zoom={cur ? 13 : 4} className="h-full w-full" scrollWheelZoom={false}>
          <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
          <Clicker onPick={(lat, lon) => onChange({ name: cur?.name || 'Pinned venue', lat: +lat.toFixed(5), lon: +lon.toFixed(5) })} />
          <Fly to={fly} />
          {venues.map((v, i) => v.lat ? (
            <CircleMarker key={i} center={[v.lat, v.lon]} radius={i === active ? 11 : 8}
              pathOptions={{ color: '#1C2142', weight: 3, fillColor: i === 0 ? '#F2A33A' : '#ffffff', fillOpacity: 1 }}>
              <Tooltip permanent direction="top" offset={[0, -10]}>{i === 0 ? 'Primary' : `Backup ${i}`}</Tooltip>
            </CircleMarker>
          ) : null)}
        </MapContainer>
      </div>
    </div>
  )
}
