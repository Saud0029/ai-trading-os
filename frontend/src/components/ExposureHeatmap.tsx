import type { ExposureReport } from '@/lib/api'

interface Props {
  data: ExposureReport | null
  loading: boolean
}

function pctColor(pct: number): string {
  if (pct >= 0.4) return 'bg-accent-red/30 border-accent-red/40 text-accent-red'
  if (pct >= 0.25) return 'bg-accent-amber/20 border-accent-amber/40 text-accent-amber'
  if (pct >= 0.1) return 'bg-accent-blue/15 border-accent-blue/30 text-accent-blue'
  return 'bg-surface-700 border-border-subtle text-slate-400'
}

function fmt$(v: string) {
  const n = parseFloat(v)
  if (Math.abs(n) >= 1000) return `$${(n / 1000).toFixed(1)}k`
  return `$${n.toFixed(0)}`
}

export function ExposureHeatmap({ data, loading }: Props) {
  if (loading && !data) {
    return (
      <div className="panel p-5 h-[220px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Exposure Heatmap</span>
      </div>

      {(!data || (!data.by_symbol.length && !data.by_sector.length)) ? (
        <div className="h-[140px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600">No open exposure</span>
        </div>
      ) : (
        <div className="space-y-4">
          {data.by_symbol.length > 0 && (
            <div>
              <span className="font-mono text-[9px] text-slate-600 uppercase tracking-widest">By Symbol</span>
              <div className="mt-1.5 grid grid-cols-3 sm:grid-cols-4 gap-1.5">
                {data.by_symbol.map((s) => (
                  <div
                    key={s.symbol}
                    className={`rounded border px-2 py-1.5 ${pctColor(s.pct_of_equity)}`}
                  >
                    <div className="font-mono text-[10px] font-semibold truncate">{s.symbol.replace('/USDT', '')}</div>
                    <div className="font-mono text-[9px] opacity-80">{(s.pct_of_equity * 100).toFixed(1)}%</div>
                    <div className="font-mono text-[9px] opacity-60">{fmt$(s.value)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {data.by_sector.length > 0 && (
            <div>
              <span className="font-mono text-[9px] text-slate-600 uppercase tracking-widest">By Sector</span>
              <div className="mt-1.5 grid grid-cols-2 sm:grid-cols-3 gap-1.5">
                {data.by_sector.map((s) => (
                  <div
                    key={s.sector}
                    className={`rounded border px-2 py-1.5 ${pctColor(s.pct_of_equity)}`}
                  >
                    <div className="font-mono text-[9px] font-semibold truncate">{s.sector.replace('_', ' ')}</div>
                    <div className="font-mono text-[9px] opacity-80">{(s.pct_of_equity * 100).toFixed(1)}%</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
