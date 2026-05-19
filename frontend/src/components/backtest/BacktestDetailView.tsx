import { BacktestRunDetail, BacktestComparisonResult, BacktestTradeRecord } from '@/lib/api'
import { MetricsPanel } from './MetricsPanel'
import { BacktestEquityCurveChart } from './EquityCurveChart'
import { BacktestDrawdownChart } from './DrawdownChart'
import { TradeReplayTable } from './TradeReplayTable'
import { SweepResultsTable } from './SweepResultsTable'
import { PortfolioSummaryPanel } from './PortfolioSummaryPanel'
import { ComparisonView } from './ComparisonView'

interface Props {
  run: BacktestRunDetail | null
  runB?: BacktestRunDetail | null
  comparison?: BacktestComparisonResult | null
  showComparison?: boolean
  trades?: BacktestTradeRecord[]
  loading?: boolean
}

function StatusOverlay({ status }: { status: string }) {
  if (status === 'running') {
    return (
      <div className="panel p-8 flex flex-col items-center justify-center gap-3">
        <div className="w-6 h-6 rounded-full border-2 border-accent-blue border-t-transparent animate-spin" />
        <span className="font-mono text-[11px] text-slate-500">Backtest running…</span>
      </div>
    )
  }
  if (status === 'failed') {
    return (
      <div className="panel p-6 text-center">
        <span className="font-mono text-[12px] text-accent-red">Run failed</span>
      </div>
    )
  }
  return null
}

export function BacktestDetailView({ run, runB, comparison, showComparison, trades, loading }: Props) {
  if (loading && !run) {
    return (
      <div className="panel p-8 flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!run) {
    return (
      <div className="panel p-8 flex flex-col items-center justify-center gap-2 border-dashed">
        <span className="font-mono text-[11px] text-slate-600">Select a run to view details</span>
        <span className="font-mono text-[10px] text-slate-700">Ctrl+click two runs to compare</span>
      </div>
    )
  }

  if (run.status !== 'completed') {
    return <StatusOverlay status={run.status} />
  }

  // Comparison mode
  if (showComparison && comparison && runB) {
    return (
      <div className="flex flex-col gap-4 overflow-y-auto">
        <div className="panel p-3">
          <div className="flex items-center gap-3">
            <span className="font-mono text-[10px] text-accent-green">{run.run_name || run.id.slice(0, 8)}</span>
            <span className="font-mono text-[10px] text-slate-600">vs</span>
            <span className="font-mono text-[10px] text-accent-blue">{runB.run_name || runB.id.slice(0, 8)}</span>
          </div>
        </div>
        <ComparisonView comparison={comparison} runA={run} runB={runB} />
      </div>
    )
  }

  // Detail mode
  return (
    <div className="flex flex-col gap-4 overflow-y-auto">
      {run.metrics && <MetricsPanel metrics={run.metrics} />}
      <BacktestEquityCurveChart data={run.equity_curve} initialCapital={run.config?.initial_capital} />
      <BacktestDrawdownChart data={run.equity_curve} />
      {(run.run_type === 'sweep' || run.run_type === 'walk_forward') && (
        <SweepResultsTable run={run} />
      )}
      {(run.run_type === 'portfolio' || run.run_type === 'walk_forward') && (
        <PortfolioSummaryPanel run={run} />
      )}
      {trades && trades.length > 0 && <TradeReplayTable trades={trades} />}
    </div>
  )
}
