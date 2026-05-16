import { ActivityFeed } from '@/components/ActivityFeed'
import { MetricCard } from '@/components/MetricCard'
import { PnLSummary } from '@/components/PnLSummary'
import { PositionsTable } from '@/components/PositionsTable'
import { SystemStatusPanel } from '@/components/SystemStatusPanel'
import { TopBar } from '@/components/TopBar'
import { TradeHistoryPanel } from '@/components/TradeHistoryPanel'
import { useHealth } from '@/hooks/useHealth'
import { usePnL } from '@/hooks/usePnL'
import { usePositions } from '@/hooks/usePositions'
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

  return (
    <div className="min-h-screen bg-surface-950 flex flex-col">
      <TopBar
        mode={health?.mode}
        systemStatus={health?.status ?? 'unknown'}
        wsConnected={connected}
      />

      <main className="flex-1 p-5 grid grid-cols-12 gap-4 max-w-[1800px] mx-auto w-full">

        {/* KPI row */}
        <div className="col-span-12 grid grid-cols-2 sm:grid-cols-4 gap-3">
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
            sub={`${pnl?.open_position_count ?? 0} open position${pnl?.open_position_count !== 1 ? 's' : ''}`}
            trend={pnlTrend(pnl?.unrealized_pnl)}
          />
          <MetricCard
            label="Realized P&L"
            value={fmtPnL(pnl?.realized_pnl)}
            sub={`${pnl?.total_trade_count ?? 0} total trades`}
            trend={pnlTrend(pnl?.realized_pnl)}
          />
          <MetricCard
            label="Daily P&L"
            value={fmtPnL(pnl?.daily_pnl)}
            sub={pnl ? `balance $${parseFloat(pnl.account_balance).toFixed(2)}` : 'loading…'}
            trend={pnlTrend(pnl?.daily_pnl)}
          />
        </div>

        {/* Left column */}
        <div className="col-span-12 lg:col-span-3 space-y-4">
          <SystemStatusPanel health={health} loading={healthLoading} error={healthError} />
          <PnLSummary data={pnl} loading={pnlLoading} />
        </div>

        {/* Center column */}
        <div className="col-span-12 lg:col-span-6 space-y-4">
          <PositionsTable positions={positions} loading={posLoading} />

          {/* Price chart placeholder */}
          <div className="panel p-5 h-52 flex flex-col">
            <span className="panel-header block mb-3">Price Chart</span>
            <div className="flex-1 flex items-center justify-center">
              <div className="text-center">
                <div className="font-mono text-3xl text-border-subtle mb-1">∿</div>
                <p className="font-mono text-xs text-slate-700">Market data feed — Phase 3</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right column */}
        <div className="col-span-12 lg:col-span-3 space-y-4">
          <div className="h-72">
            <TradeHistoryPanel trades={trades} loading={tradesLoading} />
          </div>
          <ActivityFeed />
        </div>

      </main>

      <footer className="h-7 flex items-center px-6 border-t border-border-subtle">
        <span className="font-mono text-[10px] text-slate-700">
          AI Trading OS · Phase 2 · Paper Mode · {new Date().getFullYear()}
        </span>
      </footer>
    </div>
  )
}
