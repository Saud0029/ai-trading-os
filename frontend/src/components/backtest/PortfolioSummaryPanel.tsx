import { BacktestRunDetail } from '@/lib/api'

interface Props {
  run: BacktestRunDetail
}

export function PortfolioSummaryPanel({ run }: Props) {
  const config = run.config
  if (!config) return null

  const strategies = config.strategies ?? (config.strategy ? [config.strategy] : [])
  if (strategies.length === 0) return null

  const capital = config.capital_per_strategy ?? {}
  const total_capital = Object.values(capital).reduce((s, v) => s + v, 0) || config.initial_capital || 10000

  return (
    <div className="panel p-4 space-y-3">
      <span className="panel-header block">Portfolio Summary</span>

      <div className="grid grid-cols-2 gap-2">
        <div className="bg-surface rounded p-2 border border-border-subtle">
          <p className="font-mono text-[9px] text-slate-600 uppercase tracking-wider mb-0.5">Active Strategies</p>
          <p className="font-mono text-[13px] text-slate-200">{strategies.length}</p>
        </div>
        <div className="bg-surface rounded p-2 border border-border-subtle">
          <p className="font-mono text-[9px] text-slate-600 uppercase tracking-wider mb-0.5">Total Capital</p>
          <p className="font-mono text-[13px] text-slate-200">${total_capital.toLocaleString()}</p>
        </div>
      </div>

      <div className="space-y-1.5">
        {strategies.map((s) => {
          const alloc = capital[s] ?? total_capital / strategies.length
          const pct = (alloc / total_capital * 100).toFixed(1)
          return (
            <div key={s} className="flex items-center justify-between py-1 border-b border-border-subtle/40">
              <span className="font-mono text-[11px] text-slate-300">{s.replace('_', ' ')}</span>
              <div className="flex items-center gap-3">
                <span className="font-mono text-[10px] text-slate-500">${alloc.toLocaleString()}</span>
                <span className="font-mono text-[10px] text-accent-blue">{pct}%</span>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
