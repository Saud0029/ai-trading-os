const BASE = '/api'

// ── Health ─────────────────────────────────────────────────────────────────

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

export interface EquityPoint {
  timestamp: string
  equity: string
  cumulative_pnl: string
}

export interface DailyPnLPoint {
  date: string
  pnl: string
  trade_count: number
}

export interface PnLHistoryResponse {
  equity_curve: EquityPoint[]
  daily_pnl: DailyPnLPoint[]
  initial_balance: string
}

// ── Strategies ─────────────────────────────────────────────────────────────

export type StrategyState = 'running' | 'paused' | 'stopped' | 'error'

export interface StrategyMetrics {
  strategy_id: string
  impl: string
  symbol: string
  timeframe: string
  state: StrategyState
  params: Record<string, unknown>
  total_trades: number
  win_rate: number
  total_profit: string
  max_drawdown: string
  profit_factor: number
  sharpe_ratio: number
  avg_trade: string
}

export interface StrategyCreateRequest {
  impl: string
  symbol: string
  timeframe?: string
  params?: Record<string, unknown>
  max_open_trades?: number
}

export interface StrategySignal {
  strategy_id: string
  action: 'buy' | 'sell' | 'hold'
  symbol: string
  confidence: number
  metadata: Record<string, unknown>
}

// ── Risk ───────────────────────────────────────────────────────────────────

export interface RiskSnapshot {
  risk_score: number
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
  daily_pnl: string
  daily_loss_pct: string
  daily_limit_used_pct: string
  open_trade_count: number
  max_simultaneous_trades: number
  open_risk_amount: string
  open_risk_pct: string
  total_exposure: string
  total_exposure_pct: string
  symbol_exposure: Record<string, string>
  strategy_trade_counts: Record<string, number>
  warnings: string[]
  alerts: string[]
  computed_at: string
}

export interface RiskConfig {
  max_risk_per_trade_pct: string
  max_daily_loss_pct: string
  max_simultaneous_trades: number
  max_portfolio_exposure_pct: string
  max_symbol_exposure_pct: string
  warning_threshold_pct: string
}

// ── HTTP client ────────────────────────────────────────────────────────────

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  if (res.status === 204) return undefined as T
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
    history: (days = 30) => request<PnLHistoryResponse>(`/pnl/history?days=${days}`),
  },

  strategies: {
    list: () => request<StrategyMetrics[]>('/strategies'),
    available: () => request<string[]>('/strategies/available'),
    leaderboard: () => request<StrategyMetrics[]>('/strategies/leaderboard'),
    create: (body: StrategyCreateRequest) =>
      request<StrategyMetrics>('/strategies', { method: 'POST', body: JSON.stringify(body) }),
    get: (id: string) => request<StrategyMetrics>(`/strategies/${id}`),
    stop: (id: string) => request<StrategyMetrics>(`/strategies/${id}/stop`, { method: 'POST' }),
    pause: (id: string) => request<StrategyMetrics>(`/strategies/${id}/pause`, { method: 'POST' }),
    resume: (id: string) => request<StrategyMetrics>(`/strategies/${id}/resume`, { method: 'POST' }),
    remove: (id: string) => request<void>(`/strategies/${id}`, { method: 'DELETE' }),
    analyze: (id: string) => request<StrategySignal>(`/strategies/${id}/analyze`, { method: 'POST' }),
  },

  risk: {
    snapshot: () => request<RiskSnapshot>('/risk/snapshot'),
    config: () => request<RiskConfig>('/risk/config'),
  },
}
