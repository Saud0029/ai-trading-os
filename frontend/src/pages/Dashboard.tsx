import { useMemo, useState } from 'react'

import {
  Activity,
  Award,
  BarChart2,
  DollarSign,
  Shield,
  Target,
  TrendingUp,
  Wallet,
  Zap,
} from 'lucide-react'

import { ActiveStrategiesPanel } from '@/components/ActiveStrategiesPanel'
import { ActivityFeed } from '@/components/ActivityFeed'
import { AdvancedAnalyticsSection } from '@/components/AdvancedAnalyticsSection'
import { AgentActivityPanel } from '@/components/AgentActivityPanel'
import { AIDecisionPanel } from '@/components/AIDecisionPanel'
import { ExposureHeatmap } from '@/components/ExposureHeatmap'
import { IntegrationStatusPanel } from '@/components/IntegrationStatusPanel'
import { LearningHistorySection } from '@/components/LearningHistorySection'
import { DailyLossIndicator } from '@/components/DailyLossIndicator'
import { ExposurePanel } from '@/components/ExposurePanel'
import { KPICard } from '@/components/KPICard'
import { OpenRiskIndicator } from '@/components/OpenRiskIndicator'
import { PortfolioOverviewPanel } from '@/components/PortfolioOverviewPanel'
import { PositionsTable } from '@/components/PositionsTable'
import { RiskScorePanel } from '@/components/RiskScorePanel'
import { RiskWarningSection } from '@/components/RiskWarningSection'
import { StrategyComparisonTable } from '@/components/StrategyComparisonTable'
import { StrategyLeaderboard } from '@/components/StrategyLeaderboard'
import { SystemStatusPanel } from '@/components/SystemStatusPanel'
import { TradeHistoryPanel } from '@/components/TradeHistoryPanel'
import { CumulativePnLChart } from '@/components/charts/CumulativePnLChart'
import { DailyPerformanceChart } from '@/components/charts/DailyPerformanceChart'
import { DrawdownChart } from '@/components/charts/DrawdownChart'
import { EquityCurveChart } from '@/components/charts/EquityCurveChart'
import { PortfolioAllocationChart } from '@/components/charts/PortfolioAllocationChart'
import { Navbar } from '@/components/layout/Navbar'
import { Sidebar, type NavSection } from '@/components/layout/Sidebar'
import { useHealth } from '@/hooks/useHealth'
import { usePnL } from '@/hooks/usePnL'
import { usePnLHistory } from '@/hooks/usePnLHistory'
import { usePortfolioAllocation } from '@/hooks/usePortfolioAllocation'
import { usePortfolioAnalytics } from '@/hooks/usePortfolioAnalytics'
import { usePortfolioOverview } from '@/hooks/usePortfolioOverview'
import { useDrawdown } from '@/hooks/useDrawdown'
import { useExposureData } from '@/hooks/useExposureData'
import { useStrategyComparison } from '@/hooks/useStrategyComparison'
import { AlertCenter } from '@/components/ops/AlertCenter'
import { LogsViewerPanel } from '@/components/ops/LogsViewerPanel'
import { ResourceMonitorPanel } from '@/components/ops/ResourceMonitorPanel'
import { ServiceStatusPanel } from '@/components/ops/ServiceStatusPanel'
import { SystemHealthPanel } from '@/components/ops/SystemHealthPanel'
import { usePositions } from '@/hooks/usePositions'
import { useRisk } from '@/hooks/useRisk'
import { useStrategies } from '@/hooks/useStrategies'
import { useTrades } from '@/hooks/useTrades'
import { useWebSocket } from '@/hooks/useWebSocket'
import type { TimeWindow } from '@/lib/api'

const DAILY_GOAL = 500

function fmt$(val: string | undefined, decimals = 2): string {
  if (!val) return '—'
  const n = parseFloat(val)
  return '$' + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals })
}

function fmtPnL(val: string | undefined): string {
  if (!val) return '—'
  const n = parseFloat(val)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function trend(val: string | number | undefined): 'up' | 'down' | 'neutral' {
  if (val === undefined || val === null) return 'neutral'
  const n = typeof val === 'string' ? parseFloat(val) : val
  return n > 0 ? 'up' : n < 0 ? 'down' : 'neutral'
}

interface DashboardProps {
  onNavigatePage?: (page: 'backtests') => void
}

export default function Dashboard({ onNavigatePage }: DashboardProps = {}) {
  const [section, setSection] = useState<NavSection>('overview')
  const [portfolioWindow, setPortfolioWindow] = useState<TimeWindow>('all')
  const [analyticsWindow, setAnalyticsWindow] = useState<TimeWindow>('all')
  const [ddWindow, setDdWindow] = useState<TimeWindow>('all')
  const [compWindow, setCompWindow] = useState<TimeWindow>('all')

  const { data: health, loading: healthLoading, error: healthError } = useHealth(10_000)
  const { connected } = useWebSocket()
  const { data: pnl } = usePnL(5_000)
  const { positions, loading: posLoading } = usePositions()
  const { trades, loading: tradesLoading } = useTrades(40)
  const { strategies, loading: strLoading, refetch: refetchStrategies } = useStrategies()
  const { data: risk, loading: riskLoading } = useRisk(8_000)
  const { data: history, loading: historyLoading } = usePnLHistory(30, 30_000)
  const { data: portfolioOverview, loading: ovLoading } = usePortfolioOverview(portfolioWindow)
  const { data: portfolioAnalytics, loading: analyticsLoading } = usePortfolioAnalytics(analyticsWindow)
  const { data: drawdownData, loading: ddLoading } = useDrawdown(ddWindow)
  const { data: allocationData, loading: allocLoading } = usePortfolioAllocation()
  const { data: comparisonData, loading: compLoading } = useStrategyComparison(compWindow)
  const { data: exposureData, loading: expLoading } = useExposureData()

  const runningBots = useMemo(
    () => strategies.filter((s) => s.state === 'running').length,
    [strategies],
  )
  const activeStrategies = useMemo(
    () => strategies.filter((s) => s.state !== 'stopped').length,
    [strategies],
  )
  const aggregateWinRate = useMemo(() => {
    const total = strategies.reduce((sum, s) => sum + s.total_trades, 0)
    if (total === 0) return null
    const wins = strategies.reduce((sum, s) => sum + s.win_rate * s.total_trades, 0)
    return (wins / total) * 100
  }, [strategies])

  const dailyGoalPct = useMemo(() => {
    if (!pnl?.daily_pnl) return 0
    const daily = parseFloat(pnl.daily_pnl)
    return Math.max(0, (daily / DAILY_GOAL) * 100)
  }, [pnl])

  const initialBalance = parseFloat(history?.initial_balance ?? '100000')

  return (
    <div className="flex h-screen bg-surface-950 overflow-hidden">
      <Sidebar
        active={section}
        onNavigate={(s) => {
          if (s === 'backtests') {
            onNavigatePage?.('backtests')
          } else {
            setSection(s)
          }
        }}
        mode={health?.mode}
        wsConnected={connected}
      />

      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <Navbar
          section={section}
          mode={health?.mode}
          wsConnected={connected}
          systemStatus={health?.status}
        />

        <main className="flex-1 overflow-y-auto px-6 py-5">
          <div key={section} className="animate-fade-in space-y-5">

            {/* ── OVERVIEW ───────────────────────────────────────────────── */}
            {section === 'overview' && (
              <>
                {/* 10 KPI cards — 5 per row */}
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
                  <KPICard
                    label="Balance"
                    value={fmt$(pnl?.account_balance)}
                    sub={pnl ? `equity ${fmt$(pnl.equity)}` : 'loading…'}
                    trend="neutral"
                    icon={Wallet}
                  />
                  <KPICard
                    label="Realized P&L"
                    value={fmtPnL(pnl?.realized_pnl)}
                    sub={pnl ? `${pnl.total_trade_count} closed trades` : undefined}
                    trend={trend(pnl?.realized_pnl)}
                    icon={TrendingUp}
                  />
                  <KPICard
                    label="Unrealized P&L"
                    value={fmtPnL(pnl?.unrealized_pnl)}
                    sub={pnl ? `${pnl.open_position_count} open positions` : undefined}
                    trend={trend(pnl?.unrealized_pnl)}
                    icon={BarChart2}
                  />
                  <KPICard
                    label="Total P&L"
                    value={fmtPnL(pnl?.total_pnl)}
                    sub={pnl ? `equity ${fmt$(pnl.equity)}` : undefined}
                    trend={trend(pnl?.total_pnl)}
                    icon={DollarSign}
                    highlight
                  />
                  <KPICard
                    label="Daily Goal"
                    value={pnl ? fmtPnL(pnl.daily_pnl) : '—'}
                    sub={`target $${DAILY_GOAL}/day`}
                    trend={trend(pnl?.daily_pnl)}
                    icon={Target}
                    progressPct={dailyGoalPct}
                  />

                  <KPICard
                    label="Win Rate"
                    value={aggregateWinRate !== null ? `${aggregateWinRate.toFixed(1)}%` : '—'}
                    sub={`${strategies.length} strategies`}
                    trend={
                      aggregateWinRate !== null
                        ? aggregateWinRate >= 50
                          ? 'up'
                          : 'down'
                        : 'neutral'
                    }
                    icon={Award}
                  />
                  <KPICard
                    label="Total Trades"
                    value={pnl?.total_trade_count ?? '—'}
                    sub={pnl ? `${pnl.open_position_count} open` : undefined}
                    trend="neutral"
                    icon={Activity}
                  />
                  <KPICard
                    label="Active Strategies"
                    value={strLoading && !strategies.length ? '—' : activeStrategies}
                    sub={`${runningBots} running`}
                    trend="neutral"
                    icon={BarChart2}
                  />
                  <KPICard
                    label="Running Bots"
                    value={strLoading && !strategies.length ? '—' : runningBots}
                    sub={`${activeStrategies - runningBots} paused`}
                    trend={runningBots > 0 ? 'up' : 'neutral'}
                    icon={Zap}
                  />
                  <KPICard
                    label="Risk Score"
                    value={riskLoading && !risk ? '—' : (risk?.risk_score ?? '—')}
                    sub={risk?.risk_level ?? 'computing…'}
                    trend={
                      risk
                        ? risk.risk_score >= 80
                          ? 'up'
                          : risk.risk_score <= 40
                            ? 'down'
                            : 'neutral'
                        : 'neutral'
                    }
                    icon={Shield}
                  />
                </div>

                {/* Charts row — equity + cumulative */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-7">
                    <EquityCurveChart
                      data={history?.equity_curve}
                      initialBalance={initialBalance}
                      loading={historyLoading}
                    />
                  </div>
                  <div className="col-span-12 lg:col-span-5">
                    <CumulativePnLChart
                      data={history?.equity_curve}
                      loading={historyLoading}
                    />
                  </div>
                </div>

                {/* Daily performance */}
                <DailyPerformanceChart data={history?.daily_pnl} loading={historyLoading} />

                {/* Positions + Trades */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-7">
                    <PositionsTable positions={positions} loading={posLoading} />
                  </div>
                  <div className="col-span-12 lg:col-span-5">
                    <TradeHistoryPanel trades={trades} loading={tradesLoading} />
                  </div>
                </div>
              </>
            )}

            {/* ── POSITIONS ──────────────────────────────────────────────── */}
            {section === 'positions' && (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="Open Positions"
                    value={pnl?.open_position_count ?? '—'}
                    trend="neutral"
                    icon={BarChart2}
                  />
                  <KPICard
                    label="Unrealized P&L"
                    value={fmtPnL(pnl?.unrealized_pnl)}
                    trend={trend(pnl?.unrealized_pnl)}
                    icon={TrendingUp}
                  />
                  <KPICard
                    label="Total Exposure"
                    value={risk ? `${parseFloat(risk.total_exposure_pct).toFixed(1)}%` : '—'}
                    sub="of equity"
                    trend="neutral"
                  />
                  <KPICard
                    label="Open Risk"
                    value={risk ? `${parseFloat(risk.open_risk_pct).toFixed(1)}%` : '—'}
                    sub="if all stops hit"
                    trend={
                      risk
                        ? parseFloat(risk.open_risk_pct) > 7
                          ? 'down'
                          : 'neutral'
                        : 'neutral'
                    }
                    icon={Shield}
                  />
                </div>
                <PositionsTable positions={positions} loading={posLoading} />
                <ExposurePanel data={risk} loading={riskLoading} />
              </>
            )}

            {/* ── TRADES ─────────────────────────────────────────────────── */}
            {section === 'trades' && (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="Total Trades"
                    value={pnl?.total_trade_count ?? '—'}
                    trend="neutral"
                    icon={Activity}
                  />
                  <KPICard
                    label="Realized P&L"
                    value={fmtPnL(pnl?.realized_pnl)}
                    trend={trend(pnl?.realized_pnl)}
                    icon={DollarSign}
                  />
                  <KPICard
                    label="Win Rate"
                    value={aggregateWinRate !== null ? `${aggregateWinRate.toFixed(1)}%` : '—'}
                    trend={
                      aggregateWinRate !== null
                        ? aggregateWinRate >= 50
                          ? 'up'
                          : 'down'
                        : 'neutral'
                    }
                    icon={Award}
                  />
                  <KPICard
                    label="Daily P&L"
                    value={fmtPnL(pnl?.daily_pnl)}
                    sub={`goal $${DAILY_GOAL}`}
                    trend={trend(pnl?.daily_pnl)}
                    icon={Target}
                    progressPct={dailyGoalPct}
                  />
                </div>
                <DailyPerformanceChart data={history?.daily_pnl} loading={historyLoading} />
                <TradeHistoryPanel trades={trades} loading={tradesLoading} />
              </>
            )}

            {/* ── STRATEGIES ─────────────────────────────────────────────── */}
            {section === 'strategies' && (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="Active Strategies"
                    value={activeStrategies}
                    sub={`${runningBots} running`}
                    trend="neutral"
                    icon={BarChart2}
                  />
                  <KPICard
                    label="Running Bots"
                    value={runningBots}
                    trend={runningBots > 0 ? 'up' : 'neutral'}
                    icon={Zap}
                  />
                  <KPICard
                    label="Win Rate"
                    value={aggregateWinRate !== null ? `${aggregateWinRate.toFixed(1)}%` : '—'}
                    trend={
                      aggregateWinRate !== null
                        ? aggregateWinRate >= 50
                          ? 'up'
                          : 'down'
                        : 'neutral'
                    }
                    icon={Award}
                  />
                  <KPICard
                    label="Total Trades"
                    value={pnl?.total_trade_count ?? '—'}
                    trend="neutral"
                    icon={Activity}
                  />
                </div>
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <ActiveStrategiesPanel
                      strategies={strategies}
                      loading={strLoading}
                      onUpdate={refetchStrategies}
                    />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <StrategyLeaderboard strategies={strategies} />
                  </div>
                </div>
                <ActivityFeed />
              </>
            )}

            {/* ── RISK ───────────────────────────────────────────────────── */}
            {section === 'risk' && (
              <>
                <RiskWarningSection data={risk} />
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="Risk Score"
                    value={risk?.risk_score ?? '—'}
                    sub={risk?.risk_level ?? 'computing…'}
                    trend={
                      risk
                        ? risk.risk_score >= 80
                          ? 'up'
                          : risk.risk_score <= 40
                            ? 'down'
                            : 'neutral'
                        : 'neutral'
                    }
                    icon={Shield}
                    highlight
                  />
                  <KPICard
                    label="Daily Loss Used"
                    value={risk ? `${parseFloat(risk.daily_limit_used_pct).toFixed(1)}%` : '—'}
                    sub="of 5% limit"
                    trend={
                      risk
                        ? parseFloat(risk.daily_limit_used_pct) > 80
                          ? 'down'
                          : 'neutral'
                        : 'neutral'
                    }
                  />
                  <KPICard
                    label="Open Risk"
                    value={risk ? `${parseFloat(risk.open_risk_pct).toFixed(1)}%` : '—'}
                    sub="if all stops hit"
                    trend={
                      risk
                        ? parseFloat(risk.open_risk_pct) > 7
                          ? 'down'
                          : 'neutral'
                        : 'neutral'
                    }
                  />
                  <KPICard
                    label="Portfolio Exposure"
                    value={risk ? `${parseFloat(risk.total_exposure_pct).toFixed(1)}%` : '—'}
                    sub="80% hard limit"
                    trend={
                      risk
                        ? parseFloat(risk.total_exposure_pct) > 64
                          ? 'down'
                          : 'neutral'
                        : 'neutral'
                    }
                  />
                </div>
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-4">
                    <RiskScorePanel data={risk} loading={riskLoading} />
                  </div>
                  <div className="col-span-12 lg:col-span-4 space-y-4">
                    <DailyLossIndicator data={risk} loading={riskLoading} />
                    <OpenRiskIndicator data={risk} loading={riskLoading} />
                  </div>
                  <div className="col-span-12 lg:col-span-4">
                    <ExposurePanel data={risk} loading={riskLoading} />
                  </div>
                </div>
              </>
            )}

            {/* ── PORTFOLIO ──────────────────────────────────────────────── */}
            {section === 'portfolio' && (
              <>
                <PortfolioOverviewPanel
                  data={portfolioOverview}
                  loading={ovLoading}
                  window={portfolioWindow}
                  onWindowChange={setPortfolioWindow}
                />
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-8">
                    <DrawdownChart
                      data={drawdownData}
                      loading={ddLoading}
                      window={ddWindow}
                      onWindowChange={setDdWindow}
                    />
                  </div>
                  <div className="col-span-12 lg:col-span-4">
                    <PortfolioAllocationChart data={allocationData} loading={allocLoading} />
                  </div>
                </div>
                <AdvancedAnalyticsSection
                  data={portfolioAnalytics}
                  loading={analyticsLoading}
                  window={analyticsWindow}
                  onWindowChange={setAnalyticsWindow}
                />
                <StrategyComparisonTable
                  data={comparisonData}
                  loading={compLoading}
                  window={compWindow}
                  onWindowChange={setCompWindow}
                />
                <ExposureHeatmap data={exposureData} loading={expLoading} />
              </>
            )}

            {/* ── AI & AGENTS ────────────────────────────────────────────── */}
            {section === 'ai' && (
              <>
                <AgentActivityPanel />
                <AIDecisionPanel />
                <LearningHistorySection />
              </>
            )}

            {/* ── INTEGRATIONS ───────────────────────────────────────────── */}
            {section === 'integrations' && (
              <>
                <IntegrationStatusPanel />
              </>
            )}

            {/* ── INFRASTRUCTURE ─────────────────────────────────────────── */}
            {section === 'infrastructure' && (
              <>
                {/* Top KPI row */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                  <KPICard
                    label="System Status"
                    value={health?.status === 'ok' ? 'Healthy' : health?.status ?? '—'}
                    sub={health?.version ?? 'loading…'}
                    trend={health?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="PostgreSQL"
                    value={health?.services?.postgres?.status ?? '—'}
                    sub={
                      health?.services?.postgres?.latency_ms != null
                        ? `${health.services.postgres.latency_ms}ms`
                        : undefined
                    }
                    trend={health?.services?.postgres?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="Redis"
                    value={health?.services?.redis?.status ?? '—'}
                    sub={
                      health?.services?.redis?.latency_ms != null
                        ? `${health.services.redis.latency_ms}ms`
                        : undefined
                    }
                    trend={health?.services?.redis?.status === 'ok' ? 'up' : 'down'}
                  />
                  <KPICard
                    label="Mode"
                    value={health?.mode?.toUpperCase() ?? '—'}
                    sub={`v${health?.version ?? '—'}`}
                    trend="neutral"
                  />
                </div>

                {/* Health + Resource monitor */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <SystemHealthPanel />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <ResourceMonitorPanel />
                  </div>
                </div>

                {/* Service status + Alert center */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <ServiceStatusPanel />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <AlertCenter />
                  </div>
                </div>

                {/* Logs viewer */}
                <LogsViewerPanel />

                {/* Activity feed */}
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-6">
                    <ActivityFeed />
                  </div>
                  <div className="col-span-12 lg:col-span-6">
                    <SystemStatusPanel
                      health={health}
                      loading={healthLoading}
                      error={healthError}
                    />
                  </div>
                </div>
              </>
            )}

          </div>
        </main>
      </div>
    </div>
  )
}
