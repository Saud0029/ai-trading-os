import { RiskSnapshot } from '@/lib/api'

interface Props {
  data: RiskSnapshot | null
  loading: boolean
}

export function DailyLossIndicator({ data, loading }: Props) {
  const usedPct = data ? parseFloat(data.daily_limit_used_pct) * 100 : 0
  const dailyPnl = data ? parseFloat(data.daily_pnl) : 0

  const barColor =
    usedPct >= 100 ? 'bg-red-400' :
    usedPct >= 80  ? 'bg-yellow-400' :
    usedPct >= 50  ? 'bg-orange-400' :
    'bg-emerald-400'

  const pnlColor = dailyPnl >= 0 ? 'text-emerald-400' : 'text-red-400'

  return (
    <div className="bg-surface-900 border border-border-subtle rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-slate-400 uppercase tracking-widest">Daily Loss</span>
        {data && (
          <span className={`font-mono text-xs ${pnlColor}`}>
            {dailyPnl >= 0 ? '+' : ''}{dailyPnl.toFixed(2)}
          </span>
        )}
      </div>

      {loading && !data ? (
        <div className="h-6 bg-surface-800 rounded animate-pulse" />
      ) : (
        <>
          <div className="flex items-end gap-1">
            <span className={`font-mono text-xl font-bold ${usedPct >= 80 ? 'text-red-400' : 'text-slate-200'}`}>
              {usedPct.toFixed(1)}%
            </span>
            <span className="font-mono text-xs text-slate-500 mb-1">of 5% limit used</span>
          </div>

          <div className="h-2 bg-surface-800 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${barColor}`}
              style={{ width: `${Math.min(usedPct, 100)}%` }}
            />
          </div>

          <div className="flex justify-between">
            <span className="font-mono text-[10px] text-slate-500">0%</span>
            <span className="font-mono text-[10px] text-slate-500">5% max</span>
          </div>
        </>
      )}
    </div>
  )
}
