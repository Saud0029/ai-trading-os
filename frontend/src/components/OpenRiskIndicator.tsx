import { RiskSnapshot } from '@/lib/api'

interface Props {
  data: RiskSnapshot | null
  loading: boolean
}

export function OpenRiskIndicator({ data, loading }: Props) {
  const riskAmount = data ? parseFloat(data.open_risk_amount) : 0
  const riskPct = data ? parseFloat(data.open_risk_pct) * 100 : 0

  const color =
    riskPct >= 10 ? 'text-red-400' :
    riskPct >= 7  ? 'text-orange-400' :
    riskPct >= 4  ? 'text-yellow-400' :
    'text-emerald-400'

  return (
    <div className="bg-surface-900 border border-border-subtle rounded-lg p-4 space-y-3">
      <span className="font-mono text-xs text-slate-400 uppercase tracking-widest block">
        Open Risk
      </span>

      {loading && !data ? (
        <div className="h-8 bg-surface-800 rounded animate-pulse" />
      ) : (
        <>
          <div className="flex items-end gap-2">
            <span className={`font-mono text-2xl font-bold ${color}`}>
              ${riskAmount.toFixed(2)}
            </span>
            <span className={`font-mono text-sm mb-0.5 ${color}`}>
              {riskPct.toFixed(2)}%
            </span>
          </div>
          <p className="font-mono text-[10px] text-slate-500">
            Max loss if all stop-losses trigger
          </p>
        </>
      )}
    </div>
  )
}
