import { useEffect, useRef, useState } from 'react'
import { CalendarPlus, ChevronDown } from 'lucide-react'

interface Ev { eventId: string; name: string; startTime: string; durationMin?: number; venues: { name: string }[] }

const utc = (d: Date) => d.toISOString().replace(/[-:]/g, '').replace(/\.\d{3}/, '')

function details(_ev: Ev, link: string) {
  return `Check the DawnReady status before you leave home (Go / Hold / Stop for fog and air quality):\n${link}`
}

function googleUrl(ev: Ev, link: string) {
  const s = new Date(ev.startTime)
  const e = new Date(s.getTime() + (ev.durationMin ?? 90) * 60000)
  const q = new URLSearchParams({ action: 'TEMPLATE', text: ev.name, dates: `${utc(s)}/${utc(e)}`,
    details: details(ev, link), location: ev.venues[0]?.name ?? '', ctz: 'Asia/Kolkata' })
  return `https://calendar.google.com/calendar/render?${q}`
}

function outlookUrl(ev: Ev, link: string) {
  const s = new Date(ev.startTime)
  const e = new Date(s.getTime() + (ev.durationMin ?? 90) * 60000)
  const q = new URLSearchParams({ path: '/calendar/action/compose', rru: 'addevent', subject: ev.name,
    startdt: s.toISOString(), enddt: e.toISOString(), body: details(ev, link), location: ev.venues[0]?.name ?? '' })
  return `https://outlook.live.com/calendar/0/action/compose?${q}`
}

function icsUrl(ev: Ev, link: string) {
  const s = new Date(ev.startTime)
  const e = new Date(s.getTime() + (ev.durationMin ?? 90) * 60000)
  // RFC 5545 TEXT escaping; every CR/LF variant is neutralised so names can't inject ICS properties
  const esc = (t: string) => t.replace(/\\/g, '\\\\').replace(/[,;]/g, '\\$&').replace(/\r\n|\r|\n/g, '\\n').replace(/[\u0000-\u001f\u007f]/g, '')
  const body = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//DawnReady//EN', 'BEGIN:VEVENT', `UID:${ev.eventId}@dawnready`,
    `DTSTAMP:${utc(new Date())}`, `DTSTART:${utc(s)}`, `DTEND:${utc(e)}`, `SUMMARY:${esc(ev.name)}`,
    `LOCATION:${esc(ev.venues[0]?.name ?? '')}`, `DESCRIPTION:${esc(details(ev, link))}`, `URL:${link}`,
    'BEGIN:VALARM', 'TRIGGER:-PT45M', 'ACTION:DISPLAY', 'DESCRIPTION:Check DawnReady status before leaving', 'END:VALARM',
    'END:VEVENT', 'END:VCALENDAR'].join('\r\n')
  return URL.createObjectURL(new Blob([body], { type: 'text/calendar' }))
}

/** Google Calendar and Outlook open pre-filled in the browser/app; Apple and others get a standard .ics file
 *  (which also carries a reminder 45 minutes before the start to check the status). */
export default function CalendarMenu({ ev }: { ev: Ev }) {
  const [open, setOpen] = useState(false)
  const ref = useRef<HTMLDivElement>(null)
  const link = `${location.origin}/e/${ev.eventId}`
  const apple = /iPhone|iPad|Macintosh/.test(navigator.userAgent)
  useEffect(() => {
    const close = (e: MouseEvent) => { if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false) }
    document.addEventListener('click', close)
    return () => document.removeEventListener('click', close)
  }, [])
  const items = [
    { label: 'Google Calendar', href: googleUrl(ev, link), external: true },
    { label: 'Apple Calendar (iPhone, Mac)', href: icsUrl(ev, link), download: `${ev.name}.ics` },
    { label: 'Outlook', href: outlookUrl(ev, link), external: true },
  ]
  if (apple) items.unshift(items.splice(1, 1)[0])
  return (
    <div ref={ref} className="relative">
      <button type="button" aria-expanded={open} aria-haspopup="menu" onClick={() => setOpen(o => !o)}
        className="inline-flex items-center gap-2 rounded-xl border border-ink/20 bg-white px-4 py-2.5 text-sm font-semibold hover:border-ink/40">
        <CalendarPlus className="h-4 w-4" aria-hidden />Add to calendar<ChevronDown className="h-4 w-4" aria-hidden />
      </button>
      {open && (
        <ul role="menu" className="absolute left-0 z-30 mt-1 w-64 overflow-hidden rounded-xl border border-ink/10 bg-white shadow-lg">
          {items.map(i => (
            <li key={i.label} role="none">
              <a role="menuitem" href={i.href} onClick={() => setOpen(false)}
                {...(i.external ? { target: '_blank', rel: 'noreferrer' } : { download: i.download })}
                className="block px-4 py-2.5 text-sm hover:bg-fog">{i.label}</a>
            </li>
          ))}
          <li role="none" className="border-t border-ink/10 px-4 py-2 text-xs text-slate-ink">Includes the live status link and a reminder to check it before you leave.</li>
        </ul>
      )}
    </div>
  )
}
