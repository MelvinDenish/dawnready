import { Link } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import cfg from '../aws-config.json'
import { api } from '../lib/api'
import type { EventItem, Latest } from '../lib/types'
import { relative, time } from '../lib/format'
import StatusHero from '../components/StatusHero'
import { Logo } from '../components/Shell'
import { currentEmail } from '../lib/auth'

const DEMO_ID = (cfg as { demoEventId?: string }).demoEventId

const EXAMPLE: Latest = {
  assessmentId: 'example', at: new Date().toISOString(), trigger: 'scheduled:t-30', decision: 'DELAY',
  headline: 'Hold the start and reassess — one or more conditions are concerning.', score: 52, confidence: 'medium',
  groundStatus: 'forecast_only', reasons: [], env: { ok: true, visibility_m: 420, aqi: 268 },
}

const MORNING = [
  ['3 hours before', 'A preview check runs on the latest forecast. The start-window planner shows whether a later start or a backup venue is better.'],
  ['60 minutes before', 'Another check. If fog is likely, the event page asks anyone arriving early for a quick ground photo.'],
  ['30 minutes before', 'The decision: Go, Hold or Stop. Everyone subscribed gets it by email, in English, Hindi and Tamil, with an audio version.'],
  ['At the start', 'A final confirmation. On Hold, DawnReady keeps rechecking every 30 minutes until conditions clear.'],
]

const AWS = [
  ['Amazon EventBridge Scheduler', 'runs every check on time, in IST'],
  ['AWS Lambda', 'fetches data, applies the rules, analyses photos'],
  ['Amazon Rekognition', 'reads distance markers and fog in ground photos'],
  ['Amazon Bedrock', 'explains decisions and writes Hindi, Tamil and English announcements; every output is checked against the rules'],
  ['Amazon Polly', 'turns announcements into Hindi and English audio'],
  ['Amazon SNS', 'emails participants when the status changes'],
  ['Amazon DynamoDB + Streams', 'keeps every assessment; status changes trigger alerts'],
  ['Amazon S3', 'stores ground photos and audio'],
  ['Amazon Cognito', 'organiser sign-in'],
  ['Amazon API Gateway', 'the app’s API'],
  ['AWS Amplify Hosting', 'serves this site'],
  ['Amazon CloudWatch + X-Ray', 'logs, traces and an ops dashboard'],
]

export default function Landing() {
  const demo = useQuery({ queryKey: ['public', DEMO_ID], enabled: !!DEMO_ID, refetchInterval: 60000,
    queryFn: () => api<{ event: EventItem }>(`/public/events/${DEMO_ID}`) })
  const ev = demo.data?.event
  const me = useQuery({ queryKey: ['me'], queryFn: currentEmail })
  return (
    <div className="min-h-screen">
      <div className="relative">
      <header className="relative mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <Logo />
        <nav className="flex items-center gap-1 whitespace-nowrap text-sm">
          {me.data ? (
            <>
              <span className="hidden px-2 text-slate-ink md:inline">Signed in as {me.data}</span>
              <Link to="/dashboard" className="rounded-lg px-3 py-1.5 font-semibold hover:bg-ink/5">My events</Link>
            </>
          ) : <Link to="/login" className="rounded-lg px-3 py-1.5 font-semibold hover:bg-ink/5">Sign in</Link>}
          <Link to="/events/new" className="rounded-lg bg-ink px-3 py-1.5 font-semibold text-white">Plan an event</Link>
        </nav>
      </header>

      <section className="relative mx-auto grid max-w-6xl items-end gap-8 px-4 pb-14 pt-6 sm:px-6 lg:grid-cols-[1fr_1.15fr]">
          <div>
            <h1 className="display text-[clamp(2.8rem,6.5vw,5.4rem)] font-extrabold leading-[0.92]">Know before the starting line.</h1>
            <p className="mt-6 max-w-[34rem] text-lg leading-relaxed text-slate-ink">
              Dawn runs, college matches and treks start when winter fog and smog are at their worst. DawnReady checks your venue before the start,
              verifies it with a photo from the ground, and tells every participant whether to go, hold or stop.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/events/new" className="rounded-xl bg-ink px-5 py-3 font-semibold text-white hover:bg-ink-2">Plan an event</Link>
              {ev && <Link to={`/e/${ev.eventId}`} className="rounded-xl border border-ink/20 bg-white px-5 py-3 font-semibold">Open the live demo event</Link>}
            </div>
          </div>
          <div>
            <StatusHero status={ev?.status ?? 'DELAY'} latest={ev?.latest ?? EXAMPLE} size="md"
              title={ev ? ev.name : 'Example: Inter-college football, Delhi'}
              subtitle={ev ? <>Live now. Starts {relative(ev.startTime)} at {time(ev.startTime)}</> : 'Illustrative values'} />
            <p className="mt-2 text-xs text-slate-ink">The fog in this picture is drawn from the real visibility reading; the haze tint follows the air-quality estimate.</p>
          </div>
      </section>
      </div>

      <main className="mx-auto max-w-6xl px-4 sm:px-6">

        <section className="grid gap-10 py-12 md:grid-cols-3">
          {[
            ['Forecast', 'Hourly visibility, humidity, wind, rain and PM2.5/PM10 for the exact venue, scored against limits for your activity: a marathon is held to stricter air limits than a yoga session.'],
            ['Ground truth', 'Anyone at the venue can upload a photo. Printed DR-25 to DR-200 markers give a metre-level reading, and it overrides the forecast when the two disagree. No photo? The decision still runs, labelled forecast-only.'],
            ['One message, everywhere', 'A live status page for WhatsApp groups, email alerts on every change, Hindi and Tamil translations, audio for the PA system, and a QR poster for the gate.'],
          ].map(([h, p]) => (
            <div key={h}><h2 className="text-2xl font-semibold">{h}</h2><p className="mt-2 leading-relaxed text-slate-ink">{p}</p></div>
          ))}
        </section>

        <section className="border-t border-ink/10 py-12">
          <h2 className="text-3xl font-bold">How a morning goes</h2>
          <ol className="mt-8 grid gap-8 md:grid-cols-4">
            {MORNING.map(([t, d]) => (
              <li key={t} className="border-l-4 border-sodium pl-4">
                <p className="display text-xl font-semibold">{t}</p>
                <p className="mt-2 text-sm leading-relaxed text-slate-ink">{d}</p>
              </li>
            ))}
          </ol>
        </section>

        <section className="grid gap-10 border-t border-ink/10 py-12 lg:grid-cols-[1fr_1.4fr]">
          <div>
            <h2 className="text-3xl font-bold">Rules decide. AI explains.</h2>
            <p className="mt-4 leading-relaxed text-slate-ink">
              Every decision comes from transparent rules you can read: which limit was crossed, by how much, and from which data source.
              Amazon Bedrock only writes the explanation and translations, and its output is rejected if it disagrees with the rules.
              Missing data never counts as safe, and Go means no configured critical risk was detected, not a guarantee.
            </p>
          </div>
          <div>
            <h2 className="text-xl font-semibold">Built on AWS</h2>
            <dl className="mt-4 grid gap-x-8 gap-y-3 sm:grid-cols-2">
              {AWS.map(([s, d]) => <div key={s}><dt className="font-semibold">{s}</dt><dd className="text-sm text-slate-ink">{d}</dd></div>)}
            </dl>
          </div>
        </section>
      </main>
      <footer className="mx-auto max-w-6xl border-t border-ink/10 px-4 py-8 text-sm text-slate-ink sm:px-6">
        DawnReady, built by Team Snowflake for Winter Hacks 2026. Weather and air-quality data from Open-Meteo (CAMS). Decision support, not a medical device.
      </footer>
    </div>
  )
}
