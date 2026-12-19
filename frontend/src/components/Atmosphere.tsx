import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import Snowfall from './Snowfall'

export type Tone = 'winter' | 'GREEN' | 'DELAY' | 'STOP' | 'REASSESS' | 'none'

const SKY: Record<Exclude<Tone, 'none'>, { bg: string; snow: number }> = {
  winter: { bg: 'linear-gradient(180deg,#C6DCEF 0%,#D9E7F4 38%,#E8EEF4 70%,#EEF1F4 100%)', snow: 0.00007 },
  GREEN: { bg: 'linear-gradient(180deg,#C7E6D6 0%,#DDEFE5 38%,#EAF2EE 70%,#EEF1F4 100%)', snow: 0.00004 },
  DELAY: { bg: 'linear-gradient(180deg,#F1DDB9 0%,#F3E7D3 38%,#F0ECE5 70%,#EEF1F4 100%)', snow: 0.00006 },
  STOP: { bg: 'linear-gradient(180deg,#D9C3CA 0%,#E6D6DB 38%,#ECE6E9 70%,#EEF1F4 100%)', snow: 0.00011 },
  REASSESS: { bg: 'linear-gradient(180deg,#CED6E2 0%,#DCE2EB 38%,#E7EBF0 70%,#EEF1F4 100%)', snow: 0.00007 },
}

const Ctx = createContext<(t: Tone) => void>(() => {})

/** Site-wide winter backdrop. Pages set the tone; event pages tint it by their readiness status. */
export function AtmosphereProvider({ children }: { children: ReactNode }) {
  const [tone, setTone] = useState<Tone>('winter')
  return (
    <Ctx.Provider value={setTone}>
      {tone !== 'none' && (
        <div aria-hidden className="no-print pointer-events-none fixed inset-0 -z-10">
          {(Object.keys(SKY) as (keyof typeof SKY)[]).map(k => (
            <div key={k} className="absolute inset-0 transition-opacity duration-1000" style={{ background: SKY[k].bg, opacity: tone === k ? 1 : 0 }} />
          ))}
          <Snowfall key={tone} density={SKY[tone].snow} />
        </div>
      )}
      {children}
    </Ctx.Provider>
  )
}

/** Set the backdrop for the current page; status strings map to their tint. */
export function useAtmosphere(tone?: string) {
  const set = useContext(Ctx)
  useEffect(() => {
    const t: Tone = tone === 'none' ? 'none' : tone && tone in SKY ? (tone as Tone) : 'winter'
    set(t)
    return () => set('winter')
  }, [tone, set])
}
