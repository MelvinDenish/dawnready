import type { ReactNode } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { currentEmail, signOut } from '../lib/auth'

export function Logo({ light }: { light?: boolean }) {
  return (
    <Link to="/" className={`flex items-center gap-2 font-semibold ${light ? 'text-white' : 'text-ink'}`}>
      <img src="/favicon.svg" alt="" className="h-7 w-7" />
      <span className="display text-lg tracking-tight">DawnReady</span>
    </Link>
  )
}

export default function Shell({ children, wide }: { children: ReactNode; wide?: boolean }) {
  const nav = useNavigate()
  const me = useQuery({ queryKey: ['me'], queryFn: currentEmail })
  return (
    <div className="min-h-screen">
      <header className="no-print border-b border-ink/10 bg-fog/90 backdrop-blur">
        <div className={`mx-auto flex items-center justify-between gap-4 px-4 py-3 sm:px-6 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>
          <Logo />
          <nav className="flex items-center gap-1 text-sm">
            {me.data ? (
              <>
                <Link to="/dashboard" className="rounded-lg px-3 py-1.5 font-semibold hover:bg-ink/5">My events</Link>
                <Link to="/events/new" className="rounded-lg bg-ink px-3 py-1.5 font-semibold text-white hover:bg-ink-2">New event</Link>
                <button className="rounded-lg px-3 py-1.5 text-slate-ink hover:bg-ink/5" onClick={async () => { await signOut(); nav('/') ; location.reload() }}>Sign out</button>
              </>
            ) : <Link to="/login" className="rounded-lg bg-ink px-3 py-1.5 font-semibold text-white">Sign in</Link>}
          </nav>
        </div>
      </header>
      <main className={`mx-auto px-4 py-6 sm:px-6 sm:py-8 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>{children}</main>
    </div>
  )
}
