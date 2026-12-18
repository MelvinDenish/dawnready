import { useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../lib/api'
import { Button, ErrorNote, inputCls } from './ui'

interface Msg { role: 'user' | 'assistant'; text: string; source?: string }
const SUGGEST = ['What if we start at 8 AM?', 'Could we switch to a walkathon instead?', 'Why are we on hold?', 'Is it safer for kids if we wait?']

export default function Copilot({ eventId }: { eventId: string }) {
  const [msgs, setMsgs] = useState<Msg[]>([])
  const [q, setQ] = useState('')
  const ask = useMutation({
    mutationFn: (question: string) => api<{ answer: string; source: string; modelId?: string }>(`/events/${eventId}/copilot`, { body: { question, history: msgs } }),
    onSuccess: (r) => setMsgs(m => [...m, { role: 'assistant', text: r.answer, source: r.source === 'bedrock' ? `Bedrock ${r.modelId}` : 'rules engine' }]),
  })
  const send = (text: string) => { if (!text.trim()) return; setMsgs(m => [...m, { role: 'user', text }]); setQ(''); ask.mutate(text) }
  return (
    <div className="space-y-4">
      <div className="space-y-3">
        {msgs.map((m, i) => (
          <div key={i} className={m.role === 'user' ? 'ml-auto max-w-[85%] rounded-2xl bg-ink px-4 py-2.5 text-white' : 'max-w-[90%] rounded-2xl bg-white px-4 py-3'}>
            <p className="whitespace-pre-wrap">{m.text}</p>
            {m.source && <p className="mt-1 text-xs text-slate-ink">Answered from {m.source}, using the same rules as the decision</p>}
          </div>
        ))}
        {ask.isPending && <p className="text-sm text-slate-ink">Checking the forecast and rules…</p>}
      </div>
      {!msgs.length && <div className="flex flex-wrap gap-2">{SUGGEST.map(s => <button key={s} onClick={() => send(s)} className="rounded-full border border-ink/20 bg-white px-3 py-1.5 text-sm hover:border-ink/40">{s}</button>)}</div>}
      <form className="flex gap-2" onSubmit={e => { e.preventDefault(); send(q) }}>
        <input className={inputCls} value={q} onChange={e => setQ(e.target.value)} placeholder="Ask about timing, format or conditions" />
        <Button type="submit" busy={ask.isPending}>Ask</Button>
      </form>
      <ErrorNote error={ask.error} />
    </div>
  )
}
