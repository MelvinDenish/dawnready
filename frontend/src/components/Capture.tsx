import { useRef, useState } from 'react'
import { Camera, ImageUp } from 'lucide-react'
import { api } from '../lib/api'
import { deviceId, toJpeg, uploadPresigned } from '../lib/photo'
import type { Observation } from '../lib/types'
import ObservationView from './Observation'
import { Button, ErrorNote, inputCls } from './ui'

/** Guided GroundCheck capture used by organiser console, trusted reporter link and participants. */
export default function Capture({ eventId, mode, token, onDone, showRaw }: {
  eventId: string; mode: 'organiser' | 'reporter' | 'participant'; token?: string; onDone?: (o: Observation) => void; showRaw?: boolean
}) {
  const fileRef = useRef<HTMLInputElement>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [blob, setBlob] = useState<Blob | null>(null)
  const [note, setNote] = useState('')
  const [phase, setPhase] = useState<'idle' | 'uploading' | 'analysing' | 'done'>('idle')
  const [obs, setObs] = useState<Observation | null>(null)
  const [err, setErr] = useState<unknown>(null)

  async function pick(f?: File) {
    if (!f) return
    setErr(null); setObs(null); setPhase('idle')
    try {
      const b = await toJpeg(f)
      setBlob(b); setPreview(URL.createObjectURL(b))
    } catch (e) { setErr(e) }
  }

  async function send() {
    if (!blob) return
    setErr(null); setPhase('uploading')
    try {
      const path = mode === 'organiser' ? `/events/${eventId}/groundcheck/presign` : `/public/events/${eventId}/groundcheck/presign`
      const r = await api<{ obsId: string; upload: { url: string; fields: Record<string, string> } }>(path,
        { body: { contentType: 'image/jpeg', note, token, deviceId: deviceId() } })
      await uploadPresigned(r.upload, blob)
      setPhase('analysing')
      for (let i = 0; i < 30; i++) {
        await new Promise(res => setTimeout(res, 1500))
        const o = await api<{ observation: Observation }>(`/public/events/${eventId}/observations/${r.obsId}`)
        if (o.observation.status !== 'uploading' && (o.observation.decision || i > 6 || o.observation.status === 'failed')) {
          setObs(o.observation); setPhase('done'); onDone?.(o.observation); return
        }
      }
      throw new Error('Analysis is taking longer than usual — check the event page in a minute.')
    } catch (e) { setErr(e); setPhase('idle') }
  }

  return (
    <div className="space-y-4">
      {phase !== 'done' && (
        <>
          <ol className="list-decimal space-y-1 pl-5 text-sm text-slate-ink">
            <li>Stand at the observation point (or the start line) and face the field or route.</li>
            <li>If DR markers are set up, keep all of them in frame. Markers are optional.</li>
            <li>Hold the phone steady, landscape, no zoom. Turn off the flash.</li>
          </ol>
          <input ref={fileRef} type="file" accept="image/*" capture="environment" className="sr-only" onChange={e => pick(e.target.files?.[0])} />
          {preview ? (
            <img src={preview} alt="Selected ground photo" className="max-h-80 w-full rounded-2xl object-cover" />
          ) : (
            <button type="button" onClick={() => fileRef.current?.click()}
              className="flex h-44 w-full flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-ink/25 bg-white text-ink hover:border-ink/50">
              <Camera className="h-8 w-8" aria-hidden />
              <span className="font-semibold">Take or choose a photo</span>
              <span className="text-xs text-slate-ink">JPEG or PNG, resized on your phone before upload</span>
            </button>
          )}
          {preview && <input className={inputCls} placeholder="Optional note, e.g. 'Fog thicker near north goal'" value={note} onChange={e => setNote(e.target.value)} maxLength={200} />}
          <div className="flex flex-wrap gap-2">
            {preview && <Button onClick={send} busy={phase !== 'idle'}><ImageUp className="h-4 w-4" />{phase === 'uploading' ? 'Uploading' : phase === 'analysing' ? 'Checking visibility' : 'Upload and check visibility'}</Button>}
            {preview && phase === 'idle' && <Button variant="ghost" onClick={() => fileRef.current?.click()}>Choose another</Button>}
          </div>
          {mode === 'participant' && <p className="text-xs text-slate-ink">Participant photos are marked unverified. They can make the status more cautious, never less.</p>}
        </>
      )}
      <ErrorNote error={err} />
      {obs && (
        <div className="space-y-3">
          <ObservationView o={obs} showRaw={showRaw} />
          {obs.retake && <p className="rounded-xl bg-hold/15 px-4 py-3 text-sm">This photo could not settle visibility. Retake it with more light, hold steady, and include the DR markers if you have them.</p>}
          <Button variant="ghost" onClick={() => { setPreview(null); setBlob(null); setObs(null); setPhase('idle') }}>Take another photo</Button>
        </div>
      )}
    </div>
  )
}
