import type { ReactNode } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { LayoutList, LogOut, Plus } from 'lucide-react'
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
  const loc = useLocation()
  const me = useQuery({ queryKey: ['me'], queryFn: currentEmail })
  return (
    <div className="min-h-screen">
      <header className="no-print sticky top-0 z-30 border-b border-white/50 bg-white/45 backdrop-blur-md">
        <div className={`mx-auto flex items-center justify-between gap-4 px-4 py-3 sm:px-6 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>
          <Logo />
          <nav className="flex items-center gap-1 whitespace-nowrap text-sm">
            {me.data ? (
              <>
                <Link to="/dashboard" aria-label="My events" className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold hover:bg-ink/5">
                  <LayoutList className="h-4 w-4 sm:hidden" aria-hidden /><span className="hidden sm:inline">My events</span></Link>
                <Link to="/events/new" className="inline-flex items-center gap-1 rounded-lg bg-ink px-3 py-1.5 font-semibold text-white hover:bg-ink-2">
                  <Plus className="h-4 w-4" aria-hidden />New<span className="hidden sm:inline"> event</span></Link>
                <button aria-label="Sign out" className="inline-flex items-center rounded-lg px-2.5 py-1.5 text-slate-ink hover:bg-ink/5" onClick={async () => { await signOut(); nav('/'); location.reload() }}>
                  <LogOut className="h-4 w-4 sm:hidden" aria-hidden /><span className="hidden sm:inline">Sign out</span></button>
              </>
            ) : loc.pathname !== '/login' ? <Link to="/login" className="rounded-lg bg-ink px-3 py-1.5 font-semibold text-white">Sign in</Link> : null}
          </nav>
        </div>
      </header>
      <main className={`mx-auto px-4 py-6 sm:px-6 sm:py-8 ${wide ? 'max-w-6xl' : 'max-w-5xl'}`}>{children}</main>
    </div>
  )
}
