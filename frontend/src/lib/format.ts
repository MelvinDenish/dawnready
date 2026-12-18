const IST = 'Asia/Kolkata'

export const time = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', timeZone: IST }) : '—'

export const dateLong = (iso?: string | null) =>
  iso ? new Date(iso).toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short', timeZone: IST }) : '—'

export const dateTime = (iso?: string | null) => (iso ? `${dateLong(iso)}, ${time(iso)}` : '—')

export function relative(iso?: string | null, now = Date.now()) {
  if (!iso) return '—'
  const d = (new Date(iso).getTime() - now) / 60000
  const a = Math.abs(d)
  const txt = a < 1 ? 'less than a minute' : a < 60 ? `${Math.round(a)} min` : a < 60 * 36 ? `${Math.floor(a / 60)} h ${Math.round(a % 60)} min` : `${Math.round(a / 1440)} days`
  return d >= 0 ? `in ${txt}` : `${txt} ago`
}

export const km = (m?: number | null) => (m == null ? '—' : m >= 1000 ? `${(m / 1000).toFixed(1)} km` : `${Math.round(m)} m`)
export const num = (v?: number | null, digits = 0) => (v == null ? '—' : v.toFixed(digits))

/** IST wall-clock "YYYY-MM-DDTHH:mm" → ISO with +05:30 */
export const istLocalToIso = (local: string) => `${local}:00+05:30`
export const isoToIstLocal = (iso: string) => {
  const d = new Date(new Date(iso).getTime() + 330 * 60000)
  return d.toISOString().slice(0, 16)
}
