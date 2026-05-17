import { BarChart2, DollarSign, TrendingDown, TrendingUp } from 'lucide-react'
import { KPICard } from '@/components/KPICard'
import type { PortfolioOverview, TimeWindow } from '@/lib/api'

interface Props {
  data: PortfolioOverview | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

function fmt$(v: string | undefined) {
  if (!v) return '—'
  const n = parseFloat(v)
  return '$' + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function fmtPct(v: number | null | undefined) {
  if (v == null) return '—'
  return (v * 100).toFixed(2) + '%'
}

function fmtPnL(v: string | undefined) {
  if (!v) return '—'
  const n = parseFloat(v)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

export function PortfolioOverviewPanel({ data, loading, window, onWindowChange }: Props) {
  const violations = data?.constraint_violations.filter((v) => v.breached) ?? []

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Portfolio Overview</span>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {violations.length > 0 && (
        <div className="mb-4 space-y-1">
          {violations.map((v) => (
            <div
              key={v.name}
              className="flex items-center gap-2 px-3 py-1.5 rounded bg-accent-red/10 border border-accent-red/20"
            >
              <span className="font-mono text-[10px] text-accent-red">{v.description}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <KPICard
          label="Equity"
          value={loading && !data ? '—' : fmt$(data?.equity)}
          sub={data ? `balance ${fmt$(data.account_balance)}` : undefined}
          trend="neutral"
          icon={DollarSign}
        />
        <KPICard
          label="Realized P&L"
          value={loading && !data ? '—' : fmtPnL(data?.realized_pnl)}
          sub={data ? `${data.total_trade_count} trades` : undefined}
          trend={data ? (parseFloat(data.realized_pnl) >= 0 ? 'up' : 'down') : 'neutral'}
          icon={TrendingUp}
        />
        <KPICard
          label="Unrealized P&L"
          value={loading && !data ? '—' : fmtPnL(data?.unrealized_pnl)}
          sub={data ? `${data.open_position_count} open` : undefined}
          trend={data ? (parseFloat(data.unrealized_pnl) >= 0 ? 'up' : 'down') : 'neutral'}
          icon={BarChart2}
        />
        <KPICard
          label="Max Drawdown"
          value={data ? fmtPct(data.drawdown.max_drawdown_pct) : '—'}
          sub={data ? `current ${fmtPct(data.drawdown.current_drawdown_pct)}` : undefined}
          trend={data && data.drawdown.max_drawdown_pct > 0.1 ? 'down' : 'neutral'}
          icon={TrendingDown}
        />
      </div>
    </div>
  )
}
