import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useQueryClient } from '@tanstack/react-query'
import { confirmSignUp, currentEmail, resendSignUpCode, signIn, signUp } from '../lib/auth'
import Snowfall from '../components/Snowfall'
import Shell from '../components/Shell'
import { Button, ErrorNote, Field, inputCls } from '../components/ui'

export default function Login() {
  const [mode, setMode] = useState<'in' | 'up' | 'confirm'>('in')
  const [email, setEmail] = useState('')
  const [pw, setPw] = useState('')
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState<unknown>(null)
  const nav = useNavigate()
  const qc = useQueryClient()
  useEffect(() => { currentEmail().then(e => { if (e) nav('/dashboard', { replace: true }) }) }, [nav])

  async function run(fn: () => Promise<void>) {
    setBusy(true); setErr(null)
    try { await fn() } catch (e) { setErr(e) } finally { setBusy(false) }
  }
  const doSignIn = () => run(async () => {
    const r = await signIn({ username: email, password: pw })
    if (r.nextStep.signInStep === 'CONFIRM_SIGN_UP') { setMode('confirm'); return }
    await qc.invalidateQueries({ queryKey: ['me'] })
    nav('/dashboard')
  })

  return (
    <Shell>
      <div className="relative -mx-4 -mt-6 overflow-hidden px-4 pt-6 sm:-mx-6 sm:-mt-8 sm:px-6 sm:pt-8" style={{ background: 'linear-gradient(180deg,#CFE2F2 0%,#E3EDF6 55%,#EEF1F4 100%)' }}>
      <Snowfall density={0.00009} />
      <div className="relative mx-auto max-w-md pb-16 pt-6">
        <h1 className="display text-3xl font-bold sm:text-4xl">{mode === 'up' ? 'Create an organiser account' : mode === 'confirm' ? 'Confirm your email' : 'Sign in to plan events'}</h1>
        <p className="mt-2 text-slate-ink">{mode === 'confirm' ? `We sent a 6-digit code to ${email}.` : 'Participants never need an account. They just open your event link.'}</p>
        <form className="mt-8 space-y-4" onSubmit={e => {
          e.preventDefault()
          if (mode === 'in') doSignIn()
          else if (mode === 'up') run(async () => { await signUp({ username: email, password: pw, options: { userAttributes: { email } } }); setMode('confirm') })
          else run(async () => { await confirmSignUp({ username: email, confirmationCode: code }); await doSignIn() })
        }}>
          {mode !== 'confirm' ? (
            <>
              <Field label="Email"><input className={inputCls} type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></Field>
              <Field label="Password" hint={mode === 'up' ? 'At least 8 characters, with a lowercase letter and a number.' : undefined}>
                <input className={inputCls} type="password" autoComplete={mode === 'up' ? 'new-password' : 'current-password'} required minLength={8} value={pw} onChange={e => setPw(e.target.value)} />
              </Field>
            </>
          ) : (
            <Field label="Confirmation code"><input className={inputCls} inputMode="numeric" required value={code} onChange={e => setCode(e.target.value)} /></Field>
          )}
          <ErrorNote error={err} />
          <Button type="submit" busy={busy} className="w-full">{mode === 'in' ? 'Sign in' : mode === 'up' ? 'Create account' : 'Confirm and sign in'}</Button>
        </form>
        <div className="mt-6 text-sm">
          {mode === 'in' && <button className="underline" onClick={() => setMode('up')}>New here? Create an organiser account</button>}
          {mode === 'up' && <button className="underline" onClick={() => setMode('in')}>Already have an account? Sign in</button>}
          {mode === 'confirm' && <button className="underline" onClick={() => run(async () => { await resendSignUpCode({ username: email }) })}>Send the code again</button>}
        </div>
      </div>
      </div>
    </Shell>
  )
}
