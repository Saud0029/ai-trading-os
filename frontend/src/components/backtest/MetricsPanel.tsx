import { BacktestMetrics } from '@/lib/api'

interface Props {
  metrics: BacktestMetrics
  compact?: boolean
}

interface MetricConfig {
  key: keyof BacktestMetrics
  label: string
  format: (v: number | null) => string
  threshold?: (v: number) => 'green' | 'amber' | 'red'
}

const METRICS: MetricConfig[] = [
  {
    key: 'net_return_pct',
    label: 'Net Return',
    format: (v) => v == null ? '—' : `${v >= 0 ? '+' : ''}${v.toFixed(2)}%`,
    threshold: (v) => v > 5 ? 'green' : v >= 0 ? 'amber' : 'red',
  },
  {
    key: 'sharpe_ratio',
    label: 'Sharpe',
    format: (v) => v == null ? '—' : v.toFixed(2),
    threshold: (v) => v > 1.5 ? 'green' : v > 0.5 ? 'amber' : 'red',
  },
  {
    key: 'sortino_ratio',
    label: 'Sortino',
    format: (v) => v == null ? '—' : v.toFixed(2),
    threshold: (v) => v > 2 ? 'green' : v > 1 ? 'amber' : 'red',
  },
  {
    key: 'calmar_ratio',
    label: 'Calmar',
    format: (v) => v == null ? '—' : v.toFixed(2),
    threshold: (v) => v > 1 ? 'green' : v > 0.3 ? 'amber' : 'red',
  },
  {
    key: 'max_drawdown_pct',
    label: 'Max DD',
    format: (v) => v == null ? '—' : `-${v.toFixed(2)}%`,
    threshold: (v) => v < 10 ? 'green' : v < 20 ? 'amber' : 'red',
  },
  {
    key: 'win_rate_pct',
    label: 'Win Rate',
    format: (v) => v == null ? '—' : `${v.toFixed(1)}%`,
    threshold: (v) => v > 55 ? 'green' : v > 45 ? 'amber' : 'red',
  },
  {
    key: 'profit_factor',
    label: 'Profit Factor',
    format: (v) => v == null ? '—' : (v >= 9999 ? '∞' : v.toFixed(2)),
    threshold: (v) => v > 1.5 ? 'green' : v > 1.3 ? 'amber' : 'red',
  },
  {
    key: 'total_trades',
    label: 'Trades',
    format: (v) => v == null ? '—' : String(v),
  },
  {
    key: 'avg_trade',
    label: 'Avg Trade',
    format: (v) => v == null ? '—' : `$${v.toFixed(2)}`,
    threshold: (v) => v > 0 ? 'green' : v >= -10 ? 'amber' : 'red',
  },
  {
    key: 'largest_win',
    label: 'Largest Win',
    format: (v) => v == null ? '—' : `+$${v.toFixed(2)}`,
  },
  {
    key: 'largest_loss',
    label: 'Largest Loss',
    format: (v) => v == null ? '—' : `-$${Math.abs(v).toFixed(2)}`,
  },
  {
    key: 'recovery_factor',
    label: 'Recovery',
    format: (v) => v == null ? '—' : v.toFixed(2),
    threshold: (v) => v > 2 ? 'green' : v > 1 ? 'amber' : 'red',
  },
]

const COLOR_MAP = {
  green: 'text-accent-green',
  amber: 'text-amber-400',
  red: 'text-accent-red',
}

export function MetricsPanel({ metrics, compact }: Props) {
  const visibleMetrics = compact
    ? METRICS.filter((m) =>
        ['net_return_pct', 'sharpe_ratio', 'max_drawdown_pct', 'win_rate_pct', 'profit_factor', 'total_trades'].includes(m.key as string)
      )
    : METRICS

  return (
    <div className="panel p-4">
      <span className="panel-header block mb-3">Performance Metrics</span>
      <div className="grid grid-cols-3 gap-2">
        {visibleMetrics.map(({ key, label, format, threshold }) => {
          const raw = metrics[key] as number | null
          const formatted = format(raw)
          const colorKey = threshold && raw != null ? threshold(raw) : null
          const colorClass = colorKey ? COLOR_MAP[colorKey] : 'text-slate-200'
          return (
            <div key={key} className="bg-surface rounded p-2 border border-border-subtle">
              <p className="font-mono text-[9px] text-slate-600 uppercase tracking-wider mb-0.5">{label}</p>
              <p className={`font-mono text-[13px] font-medium ${colorClass}`}>{formatted}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
