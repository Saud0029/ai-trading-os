import { BacktestComparisonResult, BacktestRunDetail, BacktestMetricDelta } from '@/lib/api'
import { BacktestEquityCurveChart } from './EquityCurveChart'
import { BacktestDrawdownChart } from './DrawdownChart'

interface Props {
  comparison: BacktestComparisonResult
  runA: BacktestRunDetail
  runB: BacktestRunDetail
}

function DeltaCell({ delta }: { delta: BacktestMetricDelta }) {
  const { value_a, value_b, winner } = delta
  if (value_a == null || value_b == null) return null

  const winnerColor = winner === 'b' ? 'text-accent-blue' : winner === 'a' ? 'text-accent-green' : 'text-slate-500'

  return (
    <div className="grid grid-cols-3 gap-2 items-center py-2 border-b border-border-subtle/40">
      <span className="font-mono text-[10px] text-slate-400 truncate">{delta.metric.replace(/_/g, ' ')}</span>
      <div className="flex items-center justify-between">
        <span className={`font-mono text-[11px] ${winner === 'a' ? 'text-accent-green font-bold' : 'text-slate-300'}`}>
          {value_a.toFixed(2)}
        </span>
        <span className={`font-mono text-[11px] ${winner === 'b' ? 'text-accent-blue font-bold' : 'text-slate-300'}`}>
          {value_b.toFixed(2)}
        </span>
      </div>
      <span className={`font-mono text-[10px] text-right ${winnerColor}`}>
        {delta.delta != null ? (delta.delta >= 0 ? '+' : '') + delta.delta.toFixed(2) : '—'}
      </span>
    </div>
  )
}

export function ComparisonView({ comparison, runA, runB }: Props) {
  const nameA = runA.run_name || runA.id.slice(0, 8)
  const nameB = runB.run_name || runB.id.slice(0, 8)

  const configDiffKeys = Object.keys(comparison.config_diff)

  // Adapt drawdown-only arrays to the shape BacktestDrawdownChart expects (it only reads ts + drawdown_pct)
  const ddCurveA = comparison.drawdown_curve_a as any
  const ddCurveB = comparison.drawdown_curve_b as any

  return (
    <div className="flex flex-col gap-4">
      {/* Metrics header */}
      <div className="panel p-4">
        <div className="grid grid-cols-3 gap-2 mb-3">
          <span className="font-mono text-[10px] text-slate-500 uppercase">Metric</span>
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] text-accent-green uppercase">{nameA}</span>
            <span className="font-mono text-[10px] text-accent-blue uppercase">{nameB}</span>
          </div>
          <span className="font-mono text-[10px] text-slate-500 text-right uppercase">Delta (B-A)</span>
        </div>
        {comparison.deltas.map((d) => (
          <DeltaCell key={d.metric} delta={d} />
        ))}
      </div>

      {/* Overlaid equity curves */}
      <BacktestEquityCurveChart
        data={comparison.equity_curve_a}
        dataB={comparison.equity_curve_b}
        nameA={nameA}
        nameB={nameB}
      />

      {/* Overlaid drawdown curves */}
      <BacktestDrawdownChart
        data={ddCurveA}
        dataB={ddCurveB}
        nameA={nameA}
        nameB={nameB}
      />

      {/* Config diff */}
      {configDiffKeys.length > 0 && (
        <div className="panel p-4">
          <span className="panel-header block mb-3">Config Differences</span>
          <div className="space-y-2">
            {configDiffKeys.map((key) => {
              const diff = comparison.config_diff[key]
              return (
                <div key={key} className="grid grid-cols-3 gap-2">
                  <span className="font-mono text-[10px] text-slate-500">{key}</span>
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-[10px] text-slate-300">{String(diff.a ?? '—')}</span>
                    <span className="font-mono text-[10px] text-slate-300">{String(diff.b ?? '—')}</span>
                  </div>
                  <span />
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}
