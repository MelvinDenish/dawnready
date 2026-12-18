import { lazy, Suspense, useEffect, useState, type ReactNode } from 'react'
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { currentEmail } from './lib/auth'
import { Spinner } from './components/ui'
import Landing from './pages/Landing'
import PublicEvent from './pages/PublicEvent'

const Login = lazy(() => import('./pages/Login'))
const Dashboard = lazy(() => import('./pages/Dashboard'))
const NewEvent = lazy(() => import('./pages/NewEvent'))
const Console = lazy(() => import('./pages/Console'))
const CapturePage = lazy(() => import('./pages/CapturePage'))
const Poster = lazy(() => import('./pages/Poster'))
const Kit = lazy(() => import('./pages/Kit'))
const Report = lazy(() => import('./pages/Report'))

function RequireAuth({ children }: { children: ReactNode }) {
  const [state, setState] = useState<'loading' | 'in' | 'out'>('loading')
  const loc = useLocation()
  useEffect(() => { currentEmail().then(e => setState(e ? 'in' : 'out')) }, [loc.pathname])
  if (state === 'loading') return <div className="p-6"><Spinner /></div>
  return state === 'in' ? <>{children}</> : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div className="p-6"><Spinner /></div>}>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/e/:id" element={<PublicEvent />} />
          <Route path="/e/:id/poster" element={<Poster />} />
          <Route path="/v/:id" element={<CapturePage />} />
          <Route path="/kit" element={<Kit />} />
          <Route path="/dashboard" element={<RequireAuth><Dashboard /></RequireAuth>} />
          <Route path="/events/new" element={<RequireAuth><NewEvent /></RequireAuth>} />
          <Route path="/events/:id" element={<RequireAuth><Console /></RequireAuth>} />
          <Route path="/events/:id/report" element={<RequireAuth><Report /></RequireAuth>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  )
}
