import { useEffect, useState } from 'react'

const KEY = 'dr-tech'
/** "Show technical details" — off for organisers by default; turn on for demos and debugging. */
export function useTech(): [boolean, (v: boolean) => void] {
  const [on, setOn] = useState(() => localStorage.getItem(KEY) === '1')
  useEffect(() => {
    const sync = () => setOn(localStorage.getItem(KEY) === '1')
    window.addEventListener('dr-tech', sync)
    return () => window.removeEventListener('dr-tech', sync)
  }, [])
  const set = (v: boolean) => { localStorage.setItem(KEY, v ? '1' : '0'); window.dispatchEvent(new Event('dr-tech')) }
  return [on, set]
}
