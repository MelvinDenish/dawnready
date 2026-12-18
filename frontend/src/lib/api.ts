import cfg from '../aws-config.json'
import { idToken } from './auth'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) { super(message); this.status = status }
}

export async function api<T = any>(path: string, opts: { method?: string; body?: unknown; auth?: boolean } = {}): Promise<T> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  if (opts.auth !== false && !path.startsWith('/public')) {
    const t = await idToken()
    if (t) headers.Authorization = t
  }
  const res = await fetch(cfg.apiUrl + path, {
    method: opts.method ?? (opts.body ? 'POST' : 'GET'),
    headers,
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  })
  const text = await res.text()
  const data = text ? JSON.parse(text) : {}
  if (!res.ok) throw new ApiError(res.status, data.error || data.message || `Request failed (${res.status})`)
  return data as T
}

export const apiBase = cfg.apiUrl
