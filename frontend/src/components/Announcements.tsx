import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Mail, MessageCircle, Volume2 } from 'lucide-react'
import { api } from '../lib/api'
import type { Announcement, EventItem } from '../lib/types'
import { meta } from '../lib/status'
import { relative } from '../lib/format'
import { Button, ErrorNote } from './ui'

export const LANGS: { id: string; label: string }[] = [
  { id: 'en', label: 'English' }, { id: 'hi', label: 'हिन्दी' }, { id: 'ta', label: 'தமிழ்' },
]

export function waLink(text: string) {
  return `https://wa.me/?text=${encodeURIComponent(text)}`
}

export function AudioButton({ url, label }: { url?: string; label: string }) {
  if (!url) return null
  return (
    <button type="button" onClick={() => new Audio(url).play()}
      className="inline-flex items-center gap-1.5 rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm font-semibold hover:border-ink/40">
      <Volume2 className="h-4 w-4" aria-hidden /> {label}
    </button>
  )
}

/** Plays text with the device's own speech voice (used for Tamil: Amazon Polly has no Tamil voice). */
export function DeviceVoiceButton({ text, lang, label }: { text?: string; lang: string; label: string }) {
  const [voice, setVoice] = useState<SpeechSynthesisVoice | null>(null)
  useEffect(() => {
    if (!('speechSynthesis' in window)) return
    const pick = () => setVoice(speechSynthesis.getVoices().find(v => v.lang.toLowerCase().startsWith(lang.slice(0, 2))) ?? null)
    pick()
    speechSynthesis.addEventListener('voiceschanged', pick)
    return () => speechSynthesis.removeEventListener('voiceschanged', pick)
  }, [lang])
  if (!text) return null
  if (!voice) return <span className="self-center text-xs text-slate-ink">Tamil audio needs a Tamil voice on your device (common on Android).</span>
  const speak = () => {
    speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(text.split('\n')[0].replace(/[✅⏸️⛔🔄]/gu, ''))
    u.voice = voice; u.lang = voice.lang; u.rate = 0.95
    speechSynthesis.speak(u)
  }
  return (
    <button type="button" onClick={speak}
      className="inline-flex items-center gap-1.5 rounded-xl border border-ink/20 bg-white px-3 py-2 text-sm font-semibold hover:border-ink/40">
      <Volume2 className="h-4 w-4" aria-hidden /> {label}
    </button>
  )
}

export default function Announcements({ ev }: { ev: EventItem }) {
  const qc = useQueryClient()
  const ann = ev.announcement
  const [lang, setLang] = useState('en')
  const [drafts, setDrafts] = useState<Record<string, string>>(ann?.texts ?? {})
  useEffect(() => { if (ann?.texts) setDrafts(ann.texts) }, [ann?.at])  // eslint-disable-line react-hooks/exhaustive-deps

  const gen = useMutation({
    mutationFn: (texts?: Record<string, string>) => api<{ announcement: Announcement }>(`/events/${ev.eventId}/announcements`, { body: texts ? { texts } : {} }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['event', ev.eventId] }),
  })
  const notify = useMutation({
    mutationFn: () => api<{ messageId: string }>(`/events/${ev.eventId}/notify`, { body: {} }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['event', ev.eventId] }),
  })
  const subs = useQuery({ queryKey: ['subs', ev.eventId], queryFn: () => api<{ confirmed: number; pending: number }>(`/events/${ev.eventId}/subscribers`) })
  const stale = ann && ann.status !== ev.status
  const edited = ann && Object.keys(drafts).some(k => drafts[k] !== ann.texts[k])

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        {ann ? (
          <>Current announcement for <strong>{meta(ann.status).word}</strong>, {ann.source === 'bedrock' ? 'drafted by AI and checked against the decision' : ann.source === 'organiser-edited' ? 'edited by you' : 'written from DawnReady’s standard wording'}, {relative(ann.at)}{ann.auto && ', published automatically when the status changed'}.</>
        ) : 'No announcement yet.'}
        {stale && <span className="rounded bg-hold/25 px-2 py-0.5 font-semibold">Status changed since — regenerate</span>}
      </div>
      <div role="tablist" className="flex gap-1">
        {LANGS.map(l => (
          <button key={l.id} role="tab" aria-selected={lang === l.id} onClick={() => setLang(l.id)}
            className={`rounded-lg px-3 py-1.5 text-sm font-semibold lang-${l.id} ${lang === l.id ? 'bg-ink text-white' : 'hover:bg-ink/5'}`}>{l.label}</button>
        ))}
      </div>
      <textarea className={`lang-${lang} min-h-40 w-full rounded-2xl border border-ink/15 bg-white p-4 text-[15px] leading-relaxed outline-none focus:border-ink/50`}
        value={drafts[lang] ?? ''} onChange={e => setDrafts({ ...drafts, [lang]: e.target.value })}
        aria-label={`Announcement in ${LANGS.find(l => l.id === lang)?.label}`} />
      <div className="flex flex-wrap gap-2">
        <Button onClick={() => gen.mutate(undefined)} busy={gen.isPending && !gen.variables}>Regenerate in 3 languages</Button>
        {edited && <Button variant="ghost" onClick={() => gen.mutate(drafts)} busy={gen.isPending && !!gen.variables}>Publish my edits</Button>}
        {drafts[lang] && (
          <a href={waLink(drafts[lang])} target="_blank" rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-xl bg-[#1FA855] px-4 py-2.5 text-sm font-semibold text-white hover:brightness-110">
            <MessageCircle className="h-4 w-4" aria-hidden />Send on WhatsApp
          </a>
        )}
        <Button variant="ghost" onClick={() => notify.mutate()} busy={notify.isPending} disabled={!ann}><Mail className="h-4 w-4" />Email subscribers{subs.data ? ` (${subs.data.confirmed})` : ''}</Button>
        <AudioButton url={ann?.audioUrls?.en} label="Play English (Polly)" />
        <AudioButton url={ann?.audioUrls?.hi} label="Play Hindi (Polly)" />
        <DeviceVoiceButton text={ann?.texts?.ta} lang="ta-IN" label="Play Tamil (device voice)" />
      </div>
      {subs.data && subs.data.confirmed === 0 && <p className="text-sm text-slate-ink">No confirmed email subscribers yet. Add participants under <strong>Share &amp; controls → Email alerts</strong>, or share the public page where people can subscribe themselves.</p>}
      {notify.isSuccess && <p className="text-sm text-go">Emailed to everyone who confirmed their subscription.</p>}
      <ErrorNote error={gen.error || notify.error} />
    </div>
  )
}
