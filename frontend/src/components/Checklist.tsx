import { Check } from 'lucide-react'
export default function Checklist({ items }: { items?: string[] }) {
  if (!items?.length) return null
  return (
    <ul className="space-y-2">
      {items.map(t => (
        <li key={t} className="flex gap-2.5"><Check className="mt-0.5 h-4 w-4 shrink-0 text-go" aria-hidden /><span>{t}</span></li>
      ))}
    </ul>
  )
}
