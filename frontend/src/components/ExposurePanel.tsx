import { RiskSnapshot } from '@/lib/api'

interface Props {
  data: RiskSnapshot | null
  loading: boolean
}

export function ExposurePanel({ data, loading }: Props) {
  const entries = data
    ? Object.entries(data.symbol_exposure).sort((a, b) => parseFloat(b[1]) - parseFloat(a[1]))
    : []

  const equity = data && parseFloat(data.total_exposure_pct) > 0
    ? parseFloat(data.total_exposure) / parseFloat(data.total_exposure_pct)
    : 1

  return (
    <div className="bg-surface-900 border border-border-subtle rounded-lg p-4 space-y-3">
      <div className="flex items-center justify-between">
        <span className="font-mono text-xs text-slate-400 uppercase tracking-widest">Exposure</span>
        {data && (
          <span className="font-mono text-xs text-slate-400">
            {(parseFloat(data.total_exposure_pct) * 100).toFixed(1)}% of equity
          </span>
        )}
      </div>

      {loading && !data ? (
        <div className="space-y-2">
          {[1, 2].map(i => (
            <div key={i} className="h-5 bg-surface-800 rounded animate-pulse" />
          ))}
        </div>
      ) : entries.length === 0 ? (
        <p className="font-mono text-xs text-slate-600 py-2">No open positions</p>
      ) : (
        <div className="space-y-2">
          {entries.map(([symbol, value]) => {
            const pct = (parseFloat(value) / equity) * 100
            const limit = 30
            const barColor =
              pct >= limit       ? 'bg-red-400' :
              pct >= limit * 0.8 ? 'bg-yellow-400' :
              'bg-emerald-400'
            return (
              <div key={symbol} className="space-y-0.5">
                <div className="flex justify-between">
                  <span className="font-mono text-xs text-slate-300">{symbol}</span>
                  <span className="font-mono text-xs text-slate-400">
                    ${parseFloat(value).toFixed(2)} · {pct.toFixed(1)}%
                  </span>
                </div>
                <div className="h-1 bg-surface-800 rounded-full overflow-hidden">
                  <div
                    className={`h-full rounded-full ${barColor}`}
                    style={{ width: `${Math.min((pct / limit) * 100, 100)}%` }}
                  />
                </div>
              </div>
            )
          })}
        </div>
      )}

      {data && (
        <div className="pt-1 border-t border-border-subtle flex justify-between">
          <span className="font-mono text-[10px] text-slate-500">Portfolio limit</span>
          <span className="font-mono text-[10px] text-slate-500">80% of equity</span>
        </div>
      )}
    </div>
  )
}
