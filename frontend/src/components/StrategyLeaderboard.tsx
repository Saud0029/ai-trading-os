import type { StrategyMetrics } from '@/lib/api'

interface Props {
  strategies: StrategyMetrics[]
}

function pnlColor(val: string) {
  return parseFloat(val) >= 0 ? 'text-accent-green' : 'text-accent-red'
}

function stateColor(state: string) {
  const m: Record<string, string> = {
    running: 'text-accent-green',
    paused: 'text-accent-amber',
    stopped: 'text-slate-500',
    error: 'text-accent-red',
  }
  return m[state] ?? 'text-slate-500'
}

export function StrategyLeaderboard({ strategies }: Props) {
  const sorted = [...strategies].sort((a, b) => {
    if (b.total_trades === 0 && a.total_trades === 0) return 0
    return b.profit_factor - a.profit_factor
  })

  return (
    <div className="panel p-5">
      <span className="panel-header block mb-4">Strategy Leaderboard</span>

      {strategies.length === 0 && (
        <div className="flex items-center justify-center py-6">
          <span className="font-mono text-xs text-slate-600">No strategies to rank</span>
        </div>
      )}

      {strategies.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border-subtle">
                {['#', 'Strategy', 'Symbol', 'Status', 'Trades', 'Win %', 'P&L', 'PF', 'Sharpe'].map(h => (
                  <th
                    key={h}
                    className="pb-2 font-mono text-[10px] text-slate-600 uppercase tracking-wider pr-3 whitespace-nowrap"
                  >
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {sorted.map((s, i) => (
                <tr
                  key={s.strategy_id}
                  className="border-b border-border-subtle/40 hover:bg-surface-700/30 transition-colors"
                >
                  <td className="py-2 pr-3 font-mono text-[11px] text-slate-600">{i + 1}</td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-200 uppercase font-medium">
                    {s.impl}
                  </td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-slate-400">{s.symbol}</td>
                  <td className="py-2 pr-3">
                    <span className={`font-mono text-[10px] uppercase ${stateColor(s.state)}`}>
                      {s.state}
                    </span>
                  </td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">{s.total_trades}</td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">
                    {(s.win_rate * 100).toFixed(0)}%
                  </td>
                  <td className={`py-2 pr-3 font-mono text-[12px] font-medium ${pnlColor(s.total_profit)}`}>
                    {parseFloat(s.total_profit) >= 0 ? '+' : ''}
                    {parseFloat(s.total_profit).toFixed(2)}
                  </td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">
                    {s.profit_factor > 999 ? '∞' : s.profit_factor.toFixed(2)}
                  </td>
                  <td className="py-2 font-mono text-[12px] text-slate-300">
                    {s.sharpe_ratio.toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
