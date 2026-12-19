import { useAtmosphere } from '../components/Atmosphere'
import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { QRCodeSVG } from 'qrcode.react'
import { api } from '../lib/api'
import type { EventItem } from '../lib/types'
import { dateTime } from '../lib/format'
import { Button, Spinner } from '../components/ui'

export default function Poster() {
  const { id = '' } = useParams()
  const q = useQuery({ queryKey: ['public', id], queryFn: () => api<{ event: EventItem }>(`/public/events/${id}`) })
  useAtmosphere('none')
  if (!q.data) return <Spinner />
  const ev = q.data.event
  const url = `${location.origin}/e/${id}`
  return (
    <div className="mx-auto flex min-h-screen max-w-[760px] flex-col bg-white p-10 text-ink">
      <div className="no-print mb-6"><Button onClick={() => print()}>Print poster</Button></div>
      <div className="rounded-[28px] p-10 text-white" style={{ background: 'linear-gradient(180deg,#141836 0%,#3B3F72 55%,#C9806A 85%,#F2A33A 100%)' }}>
        <p className="text-lg opacity-90">Before you leave home</p>
        <h1 className="display mt-2 text-6xl font-extrabold leading-[0.95]">Is {ev.name} on?</h1>
        <p className="mt-4 text-xl">{dateTime(ev.startTime)}, {ev.venues[0]?.name}</p>
      </div>
      <div className="mt-10 flex items-center gap-10">
        <QRCodeSVG value={url} size={260} level="M" />
        <div>
          <p className="display text-3xl font-bold">Scan for live status</p>
          <p className="mt-3 text-lg">Go, Hold or Stop, checked against fog, air quality and weather before the start. Updates in English, हिन्दी and தமிழ்.</p>
          <p className="mt-4 break-all text-sm text-slate-ink">{url}</p>
        </div>
      </div>
      <p className="mt-auto pt-10 text-sm text-slate-ink">DawnReady — decision support for outdoor events. Not a safety guarantee.</p>
    </div>
  )
}
