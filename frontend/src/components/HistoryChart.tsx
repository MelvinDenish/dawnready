import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, Legend } from 'recharts'
import type { Assessment } from '../lib/types'
import { time } from '../lib/format'

export default function HistoryChart({ items }: { items: Assessment[] }) {
  const data = [...items].reverse().map(a => ({ t: time(a.at), aqi: a.env?.aqi ?? null, vis: a.env?.visibility_m != null ? +(a.env.visibility_m / 1000).toFixed(2) : null, score: a.score }))
  if (data.length < 2) return <p className="text-sm text-slate-ink">The chart appears after two or more checks.</p>
  return (
    <div className="h-64 rounded-2xl bg-white p-3">
      <ResponsiveContainer>
        <LineChart data={data} margin={{ left: 0, right: 8, top: 8 }}>
          <CartesianGrid stroke="#1C214214" />
          <XAxis dataKey="t" tick={{ fontSize: 12 }} />
          <YAxis yAxisId="l" tick={{ fontSize: 12 }} width={36} />
          <YAxis yAxisId="r" orientation="right" tick={{ fontSize: 12 }} width={36} />
          <Tooltip />
          <Legend wrapperStyle={{ fontSize: 12 }} />
          <Line yAxisId="l" type="monotone" dataKey="aqi" name="Est. AQI" stroke="#CF2E3E" strokeWidth={2.5} dot={false} />
          <Line yAxisId="l" type="monotone" dataKey="score" name="Readiness" stroke="#1C2142" strokeWidth={2.5} dot={false} />
          <Line yAxisId="r" type="monotone" dataKey="vis" name="Visibility (km)" stroke="#F2A33A" strokeWidth={2.5} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
