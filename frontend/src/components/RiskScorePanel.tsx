import { RiskSnapshot } from '@/lib/api'

interface Props {
  data: RiskSnapshot | null
  loading: boolean
}

const LEVEL_CLASSES: Record<string, { text: string; bg: string; bar: string }> = {
  LOW:      { text: 'text-emerald-400', bg: 'bg-emerald-400/10', bar: 'bg-emerald-400' },
  MEDIUM:   { text: 'text-yellow-400',  bg: 'bg-yellow-400/10',  bar: 'bg-yellow-400'  },
  HIGH:     { text: 'text-orange-400',  bg: 'bg-orange-400/10',  bar: 'bg-orange-400'  },
  CRITICAL: { text: 'text-red-400',     bg: 'bg-red-400/10',     bar: 'bg-red-400'     },
}

export function RiskScorePanel({ data, loading }: Props) {
  const level = data?.risk_level ?? 'LOW'
  const cls = LEVEL_CLASSES[level] ?? LEVEL_CLASSES.LOW
  const score = data?.risk_score ?? 100

  return (
    <div className="bg-surface-900 border border-border-subtle rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-slate-400 uppercase tracking-widest">Risk Score</span>
        {data && (
          <span className={`font-mono text-xs px-2 py-0.5 rounded ${cls.text} ${cls.bg}`}>
            {level}
          </span>
        )}
      </div>

      {loading && !data ? (
        <div className="h-8 bg-surface-800 rounded animate-pulse" />
      ) : (
        <>
          <div className="flex items-end gap-2">
            <span className={`font-mono text-3xl font-bold ${cls.text}`}>{score}</span>
            <span className="font-mono text-sm text-slate-500 mb-1">/ 100</span>
          </div>

          <div className="h-1.5 bg-surface-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${cls.bar}`}
              style={{ width: `${score}%` }}
            />
          </div>

          <div className="grid grid-cols-2 gap-x-4 gap-y-1 pt-1">
            <Metric label="Open Trades" value={`${data?.open_trade_count ?? 0} / ${data?.max_simultaneous_trades ?? 10}`} />
            <Metric label="Open Risk" value={data ? `${(parseFloat(data.open_risk_pct) * 100).toFixed(1)}%` : '—'} />
            <Metric label="Exposure" value={data ? `${(parseFloat(data.total_exposure_pct) * 100).toFixed(1)}%` : '—'} />
            <Metric label="Daily Used" value={data ? `${(parseFloat(data.daily_limit_used_pct) * 100).toFixed(1)}%` : '—'} />
          </div>
        </>
      )}
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between">
      <span className="font-mono text-[10px] text-slate-500">{label}</span>
      <span className="font-mono text-[10px] text-slate-300">{value}</span>
    </div>
  )
}
