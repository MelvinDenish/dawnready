import { useAtmosphere } from '../components/Atmosphere'
import { Button } from '../components/ui'

const MARKERS = [25, 50, 100, 200]

export default function Kit() {
  useAtmosphere('none')
  return (
    <div className="mx-auto max-w-4xl bg-white p-8 text-ink print:p-0">
      <div className="no-print mb-6 flex items-center justify-between"><h1 className="display text-3xl font-bold">Marker kit</h1><Button onClick={() => print()}>Print kit</Button></div>
      <section className="mb-10 break-after-page">
        <h2 className="display text-2xl font-semibold">How to set up the visibility ladder</h2>
        <p className="mt-2 max-w-2xl">Print the four signs (A4, landscape). Stand at the observation point, usually the start line, and pace out each distance in a straight line across the field or along the route. Fix each sign at chest height facing the observation point. A cone beside each sign helps.</p>
        <svg viewBox="0 0 800 160" className="mt-6 w-full" aria-label="Layout diagram: observation point, then markers at 25, 50, 100 and 200 metres">
          <line x1="40" y1="100" x2="780" y2="100" stroke="#1C2142" strokeWidth="2" strokeDasharray="6 6" />
          <circle cx="40" cy="100" r="12" fill="#1C2142" /><text x="40" y="140" textAnchor="middle" fontSize="14">You</text>
          {MARKERS.map((d, i) => { const x = 40 + [92, 185, 370, 740][i]; return (
            <g key={d}><rect x={x - 28} y="62" width="56" height="26" rx="3" fill="#FFD600" stroke="#1C2142" strokeWidth="2" />
              <text x={x} y="80" textAnchor="middle" fontSize="13" fontWeight="700">DR-{d}</text><text x={x} y="140" textAnchor="middle" fontSize="14">{d} m</text></g>) })}
        </svg>
        <p className="mt-4 text-sm text-slate-ink">When you upload a GroundCheck photo, Amazon Rekognition reads which signs are legible. The furthest readable sign is a lower bound on visibility: if DR-50 is readable but DR-100 is not, visibility is at least 50 m.</p>
      </section>
      {MARKERS.map(d => (
        <section key={d} className="mb-10 flex aspect-[1.414] items-center justify-center rounded-xl border-[14px] border-ink bg-[#FFD600] break-after-page print:mb-0">
          <span className="display font-extrabold tracking-tight" style={{ fontSize: 'clamp(6rem, 18vw, 15rem)' }}>DR-{d}</span>
        </section>
      ))}
    </div>
  )
}
