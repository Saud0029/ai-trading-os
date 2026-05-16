import { ActiveStrategiesPanel } from '@/components/ActiveStrategiesPanel'
import { ActivityFeed } from '@/components/ActivityFeed'
import { MetricCard } from '@/components/MetricCard'
import { PnLSummary } from '@/components/PnLSummary'
import { PositionsTable } from '@/components/PositionsTable'
import { StrategyLeaderboard } from '@/components/StrategyLeaderboard'
import { SystemStatusPanel } from '@/components/SystemStatusPanel'
import { TopBar } from '@/components/TopBar'
import { TradeHistoryPanel } from '@/components/TradeHistoryPanel'
import { useHealth } from '@/hooks/useHealth'
import { usePnL } from '@/hooks/usePnL'
import { usePositions } from '@/hooks/usePositions'
import { useStrategies } from '@/hooks/useStrategies'
import { useTrades } from '@/hooks/useTrades'
import { useWebSocket } from '@/hooks/useWebSocket'

function fmtPnL(val: string | undefined): string {
  if (!val) return '—'
  const n = parseFloat(val)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toFixed(2)
}

function pnlTrend(val: string | undefined): 'up' | 'down' | 'neutral' {
  if (!val) return 'neutral'
  const n = parseFloat(val)
  return n > 0 ? 'up' : n < 0 ? 'down' : 'neutral'
}

export default function Dashboard() {
  const { data: health, loading: healthLoading, error: healthError } = useHealth(10_000)
  const { connected } = useWebSocket()
  const { data: pnl, loading: pnlLoading } = usePnL(5_000)
  const { positions, loading: posLoading } = usePositions()
  const { trades, loading: tradesLoading } = useTrades(30)
  const { strategies, loading: strLoading, refetch: refetchStrategies } = useStrategies()

  const activeCount = strategies.filter(s => s.state === 'running').length

  return (
    <div className="min-h-screen bg-surface-950 flex flex-col">
      <TopBar
        mode={health?.mode}
        systemStatus={health?.status ?? 'unknown'}
        wsConnected={connected}
      />

      <main className="flex-1 p-5 space-y-4 max-w-[1900px] mx-auto w-full">

        {/* ── KPI row ── */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <MetricCard
            label="Total P&L"
            value={fmtPnL(pnl?.total_pnl)}
            sub={pnl ? `equity $${parseFloat(pnl.equity).toFixed(2)}` : 'loading…'}
            trend={pnlTrend(pnl?.total_pnl)}
            highlight
          />
          <MetricCard
            label="Unrealized P&L"
            value={fmtPnL(pnl?.unrealized_pnl)}
            sub={`${pnl?.open_position_count ?? 0} open`}
            trend={pnlTrend(pnl?.unrealized_pnl)}
          />
          <MetricCard
            label="Realized P&L"
            value={fmtPnL(pnl?.realized_pnl)}
            sub={`${pnl?.total_trade_count ?? 0} trades`}
            trend={pnlTrend(pnl?.realized_pnl)}
          />
          <MetricCard
            label="Active Strategies"
            value={strLoading ? '—' : String(activeCount)}
            sub={`${strategies.length} total`}
            trend="neutral"
          />
        </div>

        {/* ── Main grid ── */}
        <div className="grid grid-cols-12 gap-4">

          {/* Left column */}
          <div className="col-span-12 lg:col-span-3 space-y-4">
            <SystemStatusPanel health={health} loading={healthLoading} error={healthError} />
            <PnLSummary data={pnl} loading={pnlLoading} />
          </div>

          {/* Center column */}
          <div className="col-span-12 lg:col-span-5 space-y-4">
            <PositionsTable positions={positions} loading={posLoading} />
            <StrategyLeaderboard strategies={strategies} />
          </div>

          {/* Right column */}
          <div className="col-span-12 lg:col-span-4 space-y-4">
            <ActiveStrategiesPanel
              strategies={strategies}
              loading={strLoading}
              onUpdate={refetchStrategies}
            />
          </div>

        </div>

        {/* ── Bottom row ── */}
        <div className="grid grid-cols-12 gap-4">
          <div className="col-span-12 lg:col-span-6">
            <TradeHistoryPanel trades={trades} loading={tradesLoading} />
          </div>
          <div className="col-span-12 lg:col-span-6">
            <ActivityFeed />
          </div>
        </div>

      </main>

      <footer className="h-7 flex items-center px-6 border-t border-border-subtle">
        <span className="font-mono text-[10px] text-slate-700">
          AI Trading OS · Phase 3 · Paper Mode · {new Date().getFullYear()}
        </span>
      </footer>
    </div>
  )
}
