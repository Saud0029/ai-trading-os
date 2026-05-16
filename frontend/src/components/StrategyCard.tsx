import { useState } from 'react'
import { api, type StrategyMetrics } from '@/lib/api'

interface Props {
  strategy: StrategyMetrics
  onUpdate: () => void
}

function stateBadge(state: string) {
  const map: Record<string, string> = {
    running: 'bg-accent-green/10 text-accent-green border-accent-green/25',
    paused: 'bg-accent-amber/10 text-accent-amber border-accent-amber/25',
    stopped: 'bg-surface-600 text-slate-500 border-border-subtle',
    error: 'bg-accent-red/10 text-accent-red border-accent-red/25',
  }
  return (
    <span className={`tag border uppercase tracking-widest ${map[state] ?? 'text-slate-500'}`}>
      {state}
    </span>
  )
}

function pnlColor(val: string): string {
  return parseFloat(val) >= 0 ? 'text-accent-green' : 'text-accent-red'
}

export function StrategyCard({ strategy: s, onUpdate }: Props) {
  const [busy, setBusy] = useState(false)

  const act = async (fn: () => Promise<unknown>) => {
    setBusy(true)
    try { await fn() } finally { setBusy(false); onUpdate() }
  }

  return (
    <div className="panel p-4 flex flex-col gap-3 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <span className="font-mono text-[13px] font-semibold text-slate-200 uppercase tracking-wide">
              {s.impl}
            </span>
            {stateBadge(s.state)}
          </div>
          <span className="font-mono text-[11px] text-slate-500 mt-0.5 block">
            {s.symbol} · {s.timeframe}
          </span>
        </div>
        <span className={`font-mono text-sm font-bold ${pnlColor(s.total_profit)}`}>
          {parseFloat(s.total_profit) >= 0 ? '+' : ''}
          {parseFloat(s.total_profit).toFixed(2)}
        </span>
      </div>

      {/* Metrics grid */}
      <div className="grid grid-cols-3 gap-1.5">
        {[
          { label: 'Trades', value: String(s.total_trades) },
          { label: 'Win %', value: `${(s.win_rate * 100).toFixed(0)}%` },
          { label: 'PF', value: s.profit_factor > 999 ? '∞' : s.profit_factor.toFixed(2) },
          { label: 'Sharpe', value: s.sharpe_ratio.toFixed(2) },
          { label: 'Drawdown', value: `${(parseFloat(s.max_drawdown) * 100).toFixed(1)}%` },
          { label: 'Avg', value: `$${parseFloat(s.avg_trade).toFixed(2)}` },
        ].map(({ label, value }) => (
          <div key={label} className="bg-surface-700/60 rounded p-1.5 text-center">
            <p className="font-mono text-[9px] text-slate-600 uppercase tracking-wider">{label}</p>
            <p className="font-mono text-[12px] text-slate-300 font-medium">{value}</p>
          </div>
        ))}
      </div>

      {/* Actions */}
      <div className="flex gap-1.5">
        {s.state === 'running' && (
          <button
            onClick={() => act(() => api.strategies.pause(s.strategy_id))}
            disabled={busy}
            className="flex-1 py-1 font-mono text-[11px] text-accent-amber border border-accent-amber/25 rounded hover:bg-accent-amber/10 transition-colors disabled:opacity-40"
          >
            Pause
          </button>
        )}
        {s.state === 'paused' && (
          <button
            onClick={() => act(() => api.strategies.resume(s.strategy_id))}
            disabled={busy}
            className="flex-1 py-1 font-mono text-[11px] text-accent-green border border-accent-green/25 rounded hover:bg-accent-green/10 transition-colors disabled:opacity-40"
          >
            Resume
          </button>
        )}
        {s.state === 'running' && (
          <button
            onClick={() => act(() => api.strategies.analyze(s.strategy_id))}
            disabled={busy}
            className="flex-1 py-1 font-mono text-[11px] text-accent-blue border border-accent-blue/25 rounded hover:bg-accent-blue/10 transition-colors disabled:opacity-40"
          >
            Analyze
          </button>
        )}
        {s.state !== 'stopped' && (
          <button
            onClick={() => act(() => api.strategies.stop(s.strategy_id))}
            disabled={busy}
            className="py-1 px-2 font-mono text-[11px] text-accent-red/70 border border-accent-red/20 rounded hover:bg-accent-red/10 transition-colors disabled:opacity-40"
          >
            Stop
          </button>
        )}
      </div>
    </div>
  )
}
