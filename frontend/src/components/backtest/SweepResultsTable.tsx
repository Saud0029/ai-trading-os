import { BacktestRunDetail, BacktestMetrics } from '@/lib/api'

interface SweepRow {
  rank: number
  params: Record<string, unknown>
  metrics: BacktestMetrics
}

interface WFRow {
  window: number
  in_sample_start: string
  in_sample_end: string
  out_sample_start: string
  out_sample_end: string
  in_sample_metrics: BacktestMetrics
  out_of_sample_metrics: BacktestMetrics
}

interface Props {
  run: BacktestRunDetail
}

function fmtDate(s: string) {
  return new Date(s).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: '2-digit' })
}

function MetVal({ v, bold }: { v: number | null | undefined; bold?: boolean }) {
  if (v == null) return <span className="font-mono text-[10px] text-slate-600">—</span>
  const cls = bold ? 'font-bold' : ''
  return <span className={`font-mono text-[10px] text-slate-300 ${cls}`}>{v.toFixed(2)}</span>
}

export function SweepResultsTable({ run }: Props) {
  if (run.run_type === 'walk_forward' && run.walk_forward_windows?.length) {
    const windows: WFRow[] = run.walk_forward_windows as WFRow[]
    return (
      <div className="panel p-4">
        <span className="panel-header block mb-3">Walk-Forward Windows</span>
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border-subtle">
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Window</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Period</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">In-Sample Sharpe</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">OOS Sharpe</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">In-Sample Return</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">OOS Return</th>
                <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Overfitting</th>
              </tr>
            </thead>
            <tbody>
              {windows.map((w) => {
                const gap = w.in_sample_metrics.sharpe_ratio - w.out_of_sample_metrics.sharpe_ratio
                const overfit = gap > 0.5
                return (
                  <tr key={w.window} className="border-b border-border-subtle/40 hover:bg-white/5">
                    <td className="px-3 py-2 font-mono text-[10px] text-slate-400">W{w.window}</td>
                    <td className="px-3 py-2 font-mono text-[9px] text-slate-500">
                      {fmtDate(w.in_sample_start)}–{fmtDate(w.out_sample_end)}
                    </td>
                    <td className="px-3 py-2"><MetVal v={w.in_sample_metrics.sharpe_ratio} /></td>
                    <td className="px-3 py-2"><MetVal v={w.out_of_sample_metrics.sharpe_ratio} bold /></td>
                    <td className="px-3 py-2 font-mono text-[10px] text-slate-300">{w.in_sample_metrics.net_return_pct.toFixed(1)}%</td>
                    <td className="px-3 py-2 font-mono text-[10px] text-slate-300">{w.out_of_sample_metrics.net_return_pct.toFixed(1)}%</td>
                    <td className={`px-3 py-2 font-mono text-[10px] ${overfit ? 'text-accent-red' : 'text-accent-green'}`}>
                      {overfit ? '⚠ High' : '✓ OK'}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>
    )
  }

  if (!run.sweep_results?.length) return null

  const rows: SweepRow[] = run.sweep_results.map((r, i) => ({
    rank: i + 1,
    params: r.config,
    metrics: r.metrics,
  }))

  // Find best per metric for highlighting
  const bestSharpe = Math.max(...rows.map((r) => r.metrics.sharpe_ratio))
  const bestReturn = Math.max(...rows.map((r) => r.metrics.net_return_pct))
  const bestWinRate = Math.max(...rows.map((r) => r.metrics.win_rate_pct))
  const minDD = Math.min(...rows.map((r) => r.metrics.max_drawdown_pct))

  const paramKeys = rows.length > 0 ? Object.keys(rows[0].params) : []

  return (
    <div className="panel p-4">
      <div className="flex items-center justify-between mb-3">
        <span className="panel-header">Sweep Results</span>
        <span className="font-mono text-[10px] text-slate-600">{rows.length} combinations</span>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-border-subtle">
              <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">#</th>
              {paramKeys.map((k) => (
                <th key={k} className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">{k}</th>
              ))}
              <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Sharpe</th>
              <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Return</th>
              <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Win%</th>
              <th className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase">Max DD</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.rank} className={`border-b border-border-subtle/40 hover:bg-white/5 ${row.rank === 1 ? 'bg-accent-blue/5' : ''}`}>
                <td className="px-3 py-2 font-mono text-[10px] text-slate-400">{row.rank}</td>
                {paramKeys.map((k) => (
                  <td key={k} className="px-3 py-2 font-mono text-[10px] text-slate-300">{String(row.params[k] ?? '—')}</td>
                ))}
                <td className={`px-3 py-2 font-mono text-[10px] ${row.metrics.sharpe_ratio === bestSharpe ? 'text-accent-green font-bold' : 'text-slate-300'}`}>
                  {row.metrics.sharpe_ratio.toFixed(2)}
                </td>
                <td className={`px-3 py-2 font-mono text-[10px] ${row.metrics.net_return_pct === bestReturn ? 'text-accent-green font-bold' : 'text-slate-300'}`}>
                  {row.metrics.net_return_pct.toFixed(1)}%
                </td>
                <td className={`px-3 py-2 font-mono text-[10px] ${row.metrics.win_rate_pct === bestWinRate ? 'text-accent-green font-bold' : 'text-slate-300'}`}>
                  {row.metrics.win_rate_pct.toFixed(1)}%
                </td>
                <td className={`px-3 py-2 font-mono text-[10px] ${row.metrics.max_drawdown_pct === minDD ? 'text-accent-green font-bold' : 'text-amber-400'}`}>
                  -{row.metrics.max_drawdown_pct.toFixed(1)}%
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
