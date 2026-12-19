import { useEffect, useRef } from 'react'

/** Light pixel snowfall (square flakes, a nod to the Winter Hacks look). Decorative only:
 *  pointer-events off, pauses when hidden, and disabled for prefers-reduced-motion. */
export default function Snowfall({ density = 0.00012, className = '' }: { density?: number; className?: string }) {
  const ref = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const c = ref.current
    if (!c || matchMedia('(prefers-reduced-motion: reduce)').matches) return
    const ctx = c.getContext('2d')!
    let w = 0, h = 0, raf = 0
    type F = { x: number; y: number; s: number; v: number; d: number; a: number }
    let flakes: F[] = []
    const make = (top = false): F => ({ x: Math.random() * w, y: top ? -10 : Math.random() * h, s: 2 + Math.floor(Math.random() * 4),
      v: 0.25 + Math.random() * 0.55, d: Math.random() * Math.PI * 2, a: 0.55 + Math.random() * 0.45 })
    const resize = () => {
      const r = c.getBoundingClientRect(), dpr = Math.min(2, devicePixelRatio || 1)
      w = r.width; h = r.height; c.width = w * dpr; c.height = h * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
      flakes = Array.from({ length: Math.max(18, Math.round(w * h * density)) }, () => make())
    }
    const tick = () => {
      ctx.clearRect(0, 0, w, h)
      for (const f of flakes) {
        f.y += f.v; f.d += 0.01; f.x += Math.sin(f.d) * 0.3
        if (f.y > h + 6) Object.assign(f, make(true))
        ctx.fillStyle = `rgba(255,255,255,${f.a})`
        ctx.fillRect(Math.round(f.x), Math.round(f.y), f.s, f.s)
      }
      raf = requestAnimationFrame(tick)
    }
    const vis = () => { cancelAnimationFrame(raf); if (!document.hidden) raf = requestAnimationFrame(tick) }
    resize(); raf = requestAnimationFrame(tick)
    addEventListener('resize', resize); document.addEventListener('visibilitychange', vis)
    return () => { cancelAnimationFrame(raf); removeEventListener('resize', resize); document.removeEventListener('visibilitychange', vis) }
  }, [density])
  return <canvas ref={ref} aria-hidden className={`pointer-events-none absolute inset-0 h-full w-full ${className}`} />
}
