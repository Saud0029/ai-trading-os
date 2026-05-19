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

// ── AI / Agents ────────────────────────────────────────────────────────────

export type AIRecommendation = 'proceed' | 'hold' | 'reject'
export type AgentState = 'starting' | 'running' | 'degraded' | 'stopped'

export interface AIDecision {
  decision_id: string
  correlation_id: string
  symbol: string
  strategy_name: string
  signal_direction: 'buy' | 'sell'
  recommendation: AIRecommendation
  confidence_score: number
  reasoning: string
  risk_flags: string[]
  provider: string
  rule_gate_passed: boolean
  risk_engine_passed: boolean | null
  executed: boolean
  created_at: string
}

export interface AIDecisionsResponse {
  items: AIDecision[]
  total: number
  page: number
  page_size: number
}

export interface AgentStatus {
  agent_name: string
  state: AgentState
  last_heartbeat: string
  last_event_type: string | null
  events_processed: number
  errors: number
  restart_count: number
  heartbeat_age_seconds: number
}

export interface AgentsStatusResponse {
  agents: AgentStatus[]
  watchdog_healthy: boolean
  checked_at: string
}

export interface Lesson {
  lesson_id: string
  correlation_id: string
  pattern: string
  occurrences: number
  avg_pnl_impact: number
  last_seen_at: string
  created_at: string
}

export interface DecisionFilters {
  symbol?: string
  strategy?: string
  provider?: string
  recommendation?: string
  from_ts?: string
  to_ts?: string
  page?: number
  page_size?: number
}

// ── Integrations ───────────────────────────────────────────────────────────

export type ConnectionState = 'connected' | 'disconnected' | 'connecting' | 'error' | 'disabled'

export interface IntegrationStatus {
  name: string
  integration_type: string
  state: ConnectionState
  last_connected: string | null
  last_event_at: string | null
  error: string | null
  events_received: number
  reconnect_count: number
  latency_ms: number | null
}

export interface AllIntegrationsStatus {
  integrations: IntegrationStatus[]
  market_feed_active: boolean
  last_tick_at: string | null
  checked_at: string
}

export interface TradingViewWebhookPayload {
  secret: string
  symbol: string
  action: string
  price?: number
  strategy?: string
  message?: string
}

// ── Portfolio ──────────────────────────────────────────────────────────────

export type TimeWindow = 'daily' | 'weekly' | 'monthly' | 'all'

export interface PerformanceAnalytics {
  sharpe_ratio: number | null
  sortino_ratio: number | null
  calmar_ratio: number | null
  profit_factor: number | null
  expectancy: string | null
  max_drawdown_pct: number
  recovery_factor: number | null
  cagr: number | null
  window: string
}

export interface DrawdownSummary {
  max_drawdown_pct: number
  max_drawdown_usd: string
  current_drawdown_pct: number
  current_drawdown_usd: string
  drawdown_duration_bars: number
}

export interface DrawdownPoint {
  timestamp: string
  drawdown_pct: number
  equity: string
}

export interface DrawdownReport {
  summary: DrawdownSummary
  curve: DrawdownPoint[]
  window: string
}

export interface TradeStatistics {
  total_trades: number
  winning_trades: number
  losing_trades: number
  win_rate: number
  avg_win_usd: string | null
  avg_loss_usd: string | null
  largest_win_usd: string | null
  largest_loss_usd: string | null
  max_consecutive_wins: number
  max_consecutive_losses: number
  avg_hold_duration_hours: number | null
  window: string
}

export interface StrategyAllocation {
  strategy_id: string
  strategy_name: string
  position_value: string
  open_risk: string
  pct_of_equity: number
  open_trade_count: number
}

export interface StrategyComparison {
  strategy_id: string
  strategy_name: string
  total_trades: number
  win_rate: number
  total_pnl: string
  sharpe_ratio: number | null
  profit_factor: number | null
  max_drawdown_pct: number
  expectancy: string | null
  window: string
}

export interface ConstraintViolation {
  name: string
  current_value: number
  limit: number
  breached: boolean
  description: string
}

export interface SymbolExposure {
  symbol: string
  value: string
  pct_of_equity: number
  sector: string
}

export interface StrategyExposure {
  strategy_id: string
  value: string
  pct_of_equity: number
}

export interface SectorExposure {
  sector: string
  value: string
  pct_of_equity: number
}

export interface ExposureReport {
  by_symbol: SymbolExposure[]
  by_strategy: StrategyExposure[]
  by_sector: SectorExposure[]
  constraint_violations: ConstraintViolation[]
}

export interface PortfolioOverview {
  equity: string
  account_balance: string
  unrealized_pnl: string
  realized_pnl: string
  total_pnl: string
  open_position_count: number
  total_trade_count: number
  performance: PerformanceAnalytics
  drawdown: DrawdownSummary
  stats: TradeStatistics
  allocation: StrategyAllocation[]
  constraint_violations: ConstraintViolation[]
  window: string
  computed_at: string
}

// ── Ops ────────────────────────────────────────────────────────────────────

export interface SystemMetrics {
  cpu_percent: number
  memory_percent: number
  memory_used_mb: number
  memory_total_mb: number
  disk_percent: number
  disk_used_gb: number
  disk_total_gb: number
  timestamp: string
}

export type OpsServiceStatusValue = 'ok' | 'degraded' | 'error' | 'unknown'

export interface OpsServiceStatus {
  name: string
  status: OpsServiceStatusValue
  latency_ms: number | null
  error: string | null
  last_checked: string
}

export type AlertSeverity = 'info' | 'warning' | 'critical'

export interface Alert {
  id: string
  severity: AlertSeverity
  title: string
  message: string
  source: string
  fired_at: string
  resolved_at: string | null
  acknowledged: boolean
}

export interface AlertsResponse {
  alerts: Alert[]
  total: number
  checked_at: string
}

export interface LogEntry {
  timestamp: string
  level: string
  logger: string
  message: string
  extra: Record<string, unknown>
}

export interface LogsResponse {
  entries: LogEntry[]
  total_buffered: number
  buffer_capacity: number
}

export interface DetailedHealthResponse {
  status: 'healthy' | 'degraded' | 'unhealthy'
  environment: string
  services: OpsServiceStatus[]
  metrics: SystemMetrics
  active_alerts: number
  checked_at: string
}

// ── Backtests ──────────────────────────────────────────────────────────────

export type BacktestRunType = 'single' | 'portfolio' | 'sweep' | 'walk_forward'
export type BacktestStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface SweepConfig {
  param_grid: Record<string, unknown[]>
  max_concurrent?: number
}

export interface WalkForwardConfig {
  window_count?: number
  in_sample_ratio?: number
  step_size_days?: number | null
}

export interface BacktestConfig {
  symbol: string
  timeframe: string
  start_date: string
  end_date: string
  strategy?: string
  strategies?: string[]
  strategy_params?: Record<string, unknown>
  run_name?: string
  tags?: string[]
  initial_capital?: number
  capital_per_strategy?: Record<string, number>
  ai_enabled?: boolean
  commission_percent?: number
  slippage_bps?: number
  spread_bps?: number
  partial_fill_enabled?: boolean
  market_impact_enabled?: boolean
  warmup_bars?: number
  session_start?: string
  session_end?: string
  timezone?: string
  random_seed?: number
  priority?: number
  max_runtime_minutes?: number
  sweep_config?: SweepConfig
  walk_forward_config?: WalkForwardConfig
}

export interface BacktestMetrics {
  net_return_pct: number
  sharpe_ratio: number
  sortino_ratio: number
  calmar_ratio: number
  max_drawdown_pct: number
  max_drawdown_duration_bars: number
  win_rate_pct: number
  profit_factor: number
  total_trades: number
  avg_trade: number
  largest_win: number
  largest_loss: number
  recovery_factor: number
  cagr: number | null
  initial_capital: number
  final_equity: number
}

export interface BacktestEquityPoint {
  ts: string
  equity: number
  drawdown_pct: number
}

export interface BacktestTradeRecord {
  entry_time: string
  exit_time: string | null
  symbol: string
  side: string
  fill_price: number
  exit_price: number | null
  size: number
  pnl: number
  commission: number
  slippage_applied: number
  is_winner: boolean
}

export interface BacktestRunSummary {
  id: string
  run_name: string | null
  tags: string[]
  run_type: BacktestRunType
  status: BacktestStatus
  strategy: string | null
  net_return_pct: number | null
  sharpe_ratio: number | null
  win_rate_pct: number | null
  max_drawdown_pct: number | null
  created_at: string | null
  started_at: string | null
  completed_at: string | null
}

export interface BacktestRunDetail {
  id: string
  run_name: string | null
  tags: string[]
  run_type: BacktestRunType
  status: BacktestStatus
  config: BacktestConfig | null
  run_version: string
  metrics: BacktestMetrics | null
  equity_curve: BacktestEquityPoint[]
  sweep_results: Array<{ config: Record<string, unknown>; metrics: BacktestMetrics }> | null
  walk_forward_windows: Array<{
    window: number
    in_sample_start: string
    in_sample_end: string
    out_sample_start: string
    out_sample_end: string
    in_sample_metrics: BacktestMetrics
    out_of_sample_metrics: BacktestMetrics
  }> | null
  error: string | null
  created_at: string | null
  started_at: string | null
  completed_at: string | null
}

export interface BacktestMetricDelta {
  metric: string
  value_a: number | null
  value_b: number | null
  delta: number | null
  winner: 'a' | 'b' | 'tie' | null
  lower_is_better: boolean
}

export interface BacktestComparisonResult {
  run_id_a: string
  run_id_b: string
  deltas: BacktestMetricDelta[]
  equity_curve_a: BacktestEquityPoint[]
  equity_curve_b: BacktestEquityPoint[]
  drawdown_curve_a: Array<{ ts: string; drawdown_pct: number }>
  drawdown_curve_b: Array<{ ts: string; drawdown_pct: number }>
  config_diff: Record<string, { a: unknown; b: unknown }>
}

export interface OHLCVStatusResponse {
  symbol: string
  timeframe: string
  start: string
  end: string
  total_bars: number
  gaps: Array<{ start: string; end: string }>
  has_full_coverage: boolean
  coverage_pct: number
}

export interface BacktestRunFilters {
  run_type?: BacktestRunType
  strategy?: string
  tags?: string
  sort_by?: string
  sort_dir?: 'asc' | 'desc'
  limit?: number
  offset?: number
}

export interface BacktestTradeFilters {
  side?: 'long' | 'short'
  outcome?: 'win' | 'loss'
  sort_by?: string
  sort_dir?: 'asc' | 'desc'
  limit?: number
  offset?: number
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

  ai: {
    decisions: (filters?: DecisionFilters) => {
      const q = new URLSearchParams()
      if (filters?.symbol) q.set('symbol', filters.symbol)
      if (filters?.strategy) q.set('strategy', filters.strategy)
      if (filters?.provider) q.set('provider', filters.provider)
      if (filters?.recommendation) q.set('recommendation', filters.recommendation)
      if (filters?.from_ts) q.set('from_ts', filters.from_ts)
      if (filters?.to_ts) q.set('to_ts', filters.to_ts)
      if (filters?.page != null) q.set('page', String(filters.page))
      if (filters?.page_size != null) q.set('page_size', String(filters.page_size))
      return request<AIDecisionsResponse>(`/ai/decisions?${q}`)
    },
    decision: (id: string) => request<AIDecision>(`/ai/decisions/${id}`),
    agentsStatus: () => request<AgentsStatusResponse>('/ai/agents/status'),
    lessons: (limit = 50) => request<Lesson[]>(`/ai/lessons?limit=${limit}`),
    marketConditions: (symbol = 'BTC/USDT', limit = 20) =>
      request<unknown[]>(`/ai/market-conditions?symbol=${encodeURIComponent(symbol)}&limit=${limit}`),
    cleanup: (retention_days: number) =>
      request<{ deleted: number; retention_days: number }>('/ai/events/cleanup', {
        method: 'POST',
        body: JSON.stringify({ retention_days, confirm: true }),
      }),
  },

  integrations: {
    status: () => request<AllIntegrationsStatus>('/integrations/status'),
    integrationStatus: (name: string) => request<IntegrationStatus>(`/integrations/status/${name}`),
    tradingviewWebhook: (payload: TradingViewWebhookPayload) =>
      request<{ accepted: boolean; symbol: string; action: string; received_at: string }>(
        '/integrations/tradingview/webhook',
        { method: 'POST', body: JSON.stringify(payload) },
      ),
    telegramNotify: (text: string) => {
      const q = new URLSearchParams({ text })
      return request<{ sent: boolean; text: string }>(
        `/integrations/telegram/notify?${q}`,
        { method: 'POST' },
      )
    },
  },

  portfolio: {
    overview: (window: TimeWindow = 'all') =>
      request<PortfolioOverview>(`/portfolio/overview?window=${window}`),
    analytics: (window: TimeWindow = 'all') =>
      request<PerformanceAnalytics>(`/portfolio/analytics?window=${window}`),
    drawdown: (window: TimeWindow = 'all') =>
      request<DrawdownReport>(`/portfolio/drawdown?window=${window}`),
    allocation: () =>
      request<StrategyAllocation[]>('/portfolio/allocation'),
    strategyComparison: (window: TimeWindow = 'all') =>
      request<StrategyComparison[]>(`/portfolio/strategies/comparison?window=${window}`),
    stats: (window: TimeWindow = 'all') =>
      request<TradeStatistics>(`/portfolio/stats?window=${window}`),
    exposure: () =>
      request<ExposureReport>('/portfolio/exposure'),
  },

  ops: {
    metrics: () => request<SystemMetrics>('/ops/metrics'),
    services: () => request<OpsServiceStatus[]>('/ops/services'),
    alerts: () => request<AlertsResponse>('/ops/alerts'),
    acknowledgeAlert: (id: string) =>
      request<void>(`/ops/alerts/${id}`, { method: 'DELETE' }),
    detailedHealth: () => request<DetailedHealthResponse>('/ops/health/detailed'),
    logs: (params?: { limit?: number; level?: string }) => {
      const q = new URLSearchParams()
      if (params?.limit != null) q.set('limit', String(params.limit))
      if (params?.level) q.set('level', params.level)
      return request<LogsResponse>(`/ops/logs?${q}`)
    },
  },

  backtest: {
    createRun: (config: BacktestConfig) =>
      request<{ run_id: string }>('/backtest/runs', {
        method: 'POST',
        body: JSON.stringify(config),
      }),

    listRuns: (filters?: BacktestRunFilters) => {
      const q = new URLSearchParams()
      if (filters?.run_type) q.set('run_type', filters.run_type)
      if (filters?.strategy) q.set('strategy', filters.strategy)
      if (filters?.tags) q.set('tags', filters.tags)
      if (filters?.sort_by) q.set('sort_by', filters.sort_by)
      if (filters?.sort_dir) q.set('sort_dir', filters.sort_dir)
      if (filters?.limit != null) q.set('limit', String(filters.limit))
      if (filters?.offset != null) q.set('offset', String(filters.offset))
      return request<BacktestRunSummary[]>(`/backtest/runs?${q}`)
    },

    getRun: (id: string) =>
      request<BacktestRunDetail>(`/backtest/runs/${id}`),

    getTrades: (id: string, filters?: BacktestTradeFilters) => {
      const q = new URLSearchParams()
      if (filters?.side) q.set('side', filters.side)
      if (filters?.outcome) q.set('outcome', filters.outcome)
      if (filters?.sort_by) q.set('sort_by', filters.sort_by)
      if (filters?.sort_dir) q.set('sort_dir', filters.sort_dir)
      if (filters?.limit != null) q.set('limit', String(filters.limit))
      if (filters?.offset != null) q.set('offset', String(filters.offset))
      return request<BacktestTradeRecord[]>(`/backtest/runs/${id}/trades?${q}`)
    },

    cancelRun: (id: string) =>
      request<{ run_id: string; cancelled: boolean }>(
        `/backtest/runs/${id}/cancel`,
        { method: 'POST' },
      ),

    deleteRun: (id: string) =>
      request<void>(`/backtest/runs/${id}`, { method: 'DELETE' }),

    compare: (runIdA: string, runIdB: string) =>
      request<BacktestComparisonResult>('/backtest/compare', {
        method: 'POST',
        body: JSON.stringify({ run_id_a: runIdA, run_id_b: runIdB }),
      }),

    ohlcvStatus: (
      symbol: string,
      timeframe: string,
      start: string,
      end: string,
    ) => {
      const q = new URLSearchParams({ symbol, timeframe, start, end })
      return request<OHLCVStatusResponse>(`/backtest/ohlcv/status?${q}`)
    },

    ohlcvSeed: (symbol: string, timeframe: string, start: string, end: string) =>
      request<{ symbol: string; timeframe: string; bars_written: number }>(
        '/backtest/ohlcv/seed',
        {
          method: 'POST',
          body: JSON.stringify({ symbol, timeframe, start, end }),
        },
      ),
  },
}
