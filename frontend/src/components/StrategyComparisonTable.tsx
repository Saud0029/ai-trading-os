import type { StrategyComparison, TimeWindow } from '@/lib/api'

interface Props {
  data: StrategyComparison[]
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

function fmtPnL(v: string) {
  const n = parseFloat(v)
  const abs = Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return (n >= 0 ? '+$' : '-$') + abs
}

function fmtPct(v: number) {
  return (v * 100).toFixed(1) + '%'
}

function fmtOpt(v: number | null | undefined, decimals = 2) {
  if (v == null) return '—'
  return v.toFixed(decimals)
}

export function StrategyComparisonTable({ data, loading, window, onWindowChange }: Props) {
  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Strategy Comparison</span>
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

      {loading && !data.length ? (
        <div className="h-[80px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
        </div>
      ) : !data.length ? (
        <div className="h-[80px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600">No strategy data</span>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border-subtle">
                {['Strategy', 'Trades', 'Win Rate', 'P&L', 'Sharpe', 'PF', 'Max DD', 'Expectancy'].map((h) => (
                  <th key={h} className="pb-2 pr-4 font-mono text-[9px] text-slate-600 uppercase tracking-widest whitespace-nowrap">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row) => {
                const pnl = parseFloat(row.total_pnl)
                return (
                  <tr key={row.strategy_id} className="border-b border-border-subtle/30 hover:bg-surface-700/30 transition-colors">
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-200 max-w-[140px] truncate">
                      {row.strategy_name}
                    </td>
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-400">{row.total_trades}</td>
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-300">{fmtPct(row.win_rate)}</td>
                    <td className={`py-2 pr-4 font-mono text-[11px] ${pnl >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
                      {fmtPnL(row.total_pnl)}
                    </td>
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-300">{fmtOpt(row.sharpe_ratio)}</td>
                    <td className="py-2 pr-4 font-mono text-[11px] text-slate-300">{fmtOpt(row.profit_factor)}</td>
                    <td className={`py-2 pr-4 font-mono text-[11px] ${row.max_drawdown_pct > 0.1 ? 'text-accent-amber' : 'text-slate-300'}`}>
                      {(row.max_drawdown_pct * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 font-mono text-[11px] text-slate-300">
                      {row.expectancy ? fmtPnL(row.expectancy) : '—'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
