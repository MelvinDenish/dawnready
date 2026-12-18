import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { Loader2 } from 'lucide-react'
import { meta } from '../lib/status'

export function Button({ variant = 'primary', busy, children, className = '', ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'ghost' | 'quiet' | 'danger'; busy?: boolean }) {
  const styles = {
    primary: 'bg-ink text-white hover:bg-ink-2',
    ghost: 'border border-ink/20 bg-white text-ink hover:border-ink/40',
    quiet: 'text-ink hover:bg-ink/5',
    danger: 'bg-stop text-white hover:brightness-110',
  }[variant]
  return (
    <button {...rest} disabled={rest.disabled || busy}
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${styles} ${className}`}>
      {busy && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
      {children}
    </button>
  )
}

export function StatusPill({ status, small }: { status?: string; small?: boolean }) {
  const m = meta(status)
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full font-semibold ${small ? 'px-2 py-0.5 text-xs' : 'px-3 py-1 text-sm'}`}
      style={{ background: m.color, color: m.ink }}>
      {m.word}
    </span>
  )
}

export function Section({ title, note, children, action }: { title: string; note?: ReactNode; children: ReactNode; action?: ReactNode }) {
  return (
    <section className="border-t border-ink/10 pt-6">
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-2">
        <div>
          <h2 className="text-xl font-semibold">{title}</h2>
          {note && <p className="mt-0.5 text-sm text-slate-ink">{note}</p>}
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}

export function Spinner({ label = 'Loading' }: { label?: string }) {
  return <div className="flex items-center gap-2 py-10 text-slate-ink"><Loader2 className="h-5 w-5 animate-spin" />{label}…</div>
}

export function ErrorNote({ error }: { error: unknown }) {
  if (!error) return null
  return <p role="alert" className="rounded-xl bg-stop/10 px-4 py-3 text-sm text-stop">{(error as Error).message}</p>
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-semibold">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-xs text-slate-ink">{hint}</span>}
    </label>
  )
}

export const inputCls = 'w-full rounded-xl border border-ink/15 bg-white px-3.5 py-2.5 text-[15px] outline-none transition focus:border-ink/50'
