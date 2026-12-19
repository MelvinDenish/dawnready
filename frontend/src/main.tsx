import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import './index.css'
import './lib/auth'
import App from './App'
import { AtmosphereProvider } from './components/Atmosphere'

const qc = new QueryClient({ defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: true, staleTime: 5000 } } })

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <QueryClientProvider client={qc}><AtmosphereProvider><App /></AtmosphereProvider></QueryClientProvider>
  </StrictMode>,
)
