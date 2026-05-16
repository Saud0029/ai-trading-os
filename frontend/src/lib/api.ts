const BASE = '/api'

export type ServiceStatus = 'ok' | 'degraded' | 'error' | 'unknown'

export interface ServiceHealth {
  status: ServiceStatus
  latency_ms: number | null
  error: string | null
}

export interface HealthResponse {
  status: ServiceStatus
  mode: 'paper' | 'live'
  version: string
  services: {
    postgres: ServiceHealth
    redis: ServiceHealth
  }
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

export const api = {
  health: () => get<HealthResponse>('/health'),
}
