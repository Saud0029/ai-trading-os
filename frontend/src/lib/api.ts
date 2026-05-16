const BASE = '/api'

// ── Shared ─────────────────────────────────────────────────────────────────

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

// ── Trades ─────────────────────────────────────────────────────────────────

export type TradeStatus = 'pending' | 'open' | 'closed' | 'cancelled' | 'rejected'
export type TradeSide = 'long' | 'short'

export interface Trade {
  id: string
  symbol: string
  side: TradeSide
  status: TradeStatus
  entry_price: string
  exit_price: string | null
  quantity: string
  stop_loss: string | null
  take_profit: string | null
  realized_pnl: string | null
  commission: string
  mode: string
  strategy_id: string | null
  opened_at: string | null
  closed_at: string | null
  created_at: string
}

export interface TradeOpenRequest {
  symbol: string
  side: TradeSide
  entry_price: string
  quantity?: string
  stop_loss?: string
  take_profit?: string
  strategy_id?: string
}

export interface TradeCloseRequest {
  exit_price: string
}

// ── Positions ──────────────────────────────────────────────────────────────

export interface Position {
  id: string
  symbol: string
  side: TradeSide
  quantity: string
  avg_entry_price: string
  current_price: string
  unrealized_pnl: string
  realized_pnl: string
  mode: string
  created_at: string
  updated_at: string
}

// ── PnL ────────────────────────────────────────────────────────────────────

export interface PnLSummary {
  realized_pnl: string
  unrealized_pnl: string
  total_pnl: string
  daily_pnl: string
  account_balance: string
  equity: string
  open_position_count: number
  total_trade_count: number
}

// ── HTTP client ────────────────────────────────────────────────────────────

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json() as Promise<T>
}

export const api = {
  health: () => request<HealthResponse>('/health'),

  trades: {
    list: (params?: { status?: string; limit?: number; offset?: number }) => {
      const q = new URLSearchParams()
      if (params?.status) q.set('status', params.status)
      if (params?.limit != null) q.set('limit', String(params.limit))
      if (params?.offset != null) q.set('offset', String(params.offset))
      return request<Trade[]>(`/trades?${q}`)
    },
    get: (id: string) => request<Trade>(`/trades/${id}`),
    open: (body: TradeOpenRequest) =>
      request<Trade>('/trades', { method: 'POST', body: JSON.stringify(body) }),
    close: (id: string, body: TradeCloseRequest) =>
      request<Trade>(`/trades/${id}/close`, { method: 'POST', body: JSON.stringify(body) }),
  },

  positions: {
    list: () => request<Position[]>('/positions'),
    get: (symbol: string) => request<Position>(`/positions/${symbol}`),
  },

  pnl: {
    summary: () => request<PnLSummary>('/pnl/summary'),
  },
}
