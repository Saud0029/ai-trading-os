import type { Trade } from '@/lib/api'

interface Props {
  trades: Trade[]
  loading: boolean
}

function pnlColor(val: string | null): string {
  if (!val) return 'text-slate-500'
  return parseFloat(val) >= 0 ? 'text-accent-green' : 'text-accent-red'
}

function statusBadge(status: string) {
  const map: Record<string, string> = {
    open: 'bg-accent-blue/10 text-accent-blue border-accent-blue/20',
    closed: 'bg-surface-600 text-slate-400 border-border-subtle',
    rejected: 'bg-accent-red/10 text-accent-red border-accent-red/20',
  }
  return (
    <span className={`tag border ${map[status] ?? 'text-slate-500'}`}>
      {status}
    </span>
  )
}

export function TradeHistoryPanel({ trades, loading }: Props) {
  return (
    <div className="panel p-5 flex flex-col h-full">
      <span className="panel-header block mb-4">Trade History</span>

      {loading && trades.length === 0 && (
        <div className="space-y-1.5">
          {[1, 2, 3].map(i => <div key={i} className="h-8 bg-surface-700 rounded animate-pulse" />)}
        </div>
      )}

      {!loading && trades.length === 0 && (
        <div className="flex flex-col items-center justify-center flex-1 py-6 text-center">
          <span className="font-mono text-xs text-slate-600">No trades yet</span>
          <span className="font-mono text-[10px] text-slate-700 mt-1">Open a trade to see history</span>
        </div>
      )}

      {trades.length > 0 && (
        <div className="overflow-y-auto flex-1 space-y-1.5 min-h-0">
          {trades.map(t => (
            <div
              key={t.id}
              className="flex items-center gap-2 py-2 px-2.5 rounded-lg bg-surface-700/50 border border-border-subtle/50"
            >
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-1.5 mb-0.5">
                  <span className="font-mono text-[12px] text-slate-200 font-medium">{t.symbol}</span>
                  <span
                    className={`font-mono text-[10px] ${
                      t.side === 'long' ? 'text-accent-green' : 'text-accent-red'
                    }`}
                  >
                    {t.side.toUpperCase()}
                  </span>
                  {statusBadge(t.status)}
                </div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[10px] text-slate-600">
                    {parseFloat(t.entry_price).toFixed(2)}
                    {t.exit_price && ` → ${parseFloat(t.exit_price).toFixed(2)}`}
                  </span>
                </div>
              </div>
              <div className="text-right flex-shrink-0">
                {t.realized_pnl && (
                  <span className={`font-mono text-[12px] font-semibold ${pnlColor(t.realized_pnl)}`}>
                    {parseFloat(t.realized_pnl) >= 0 ? '+' : ''}
                    {parseFloat(t.realized_pnl).toFixed(2)}
                  </span>
                )}
                {!t.realized_pnl && t.status === 'open' && (
                  <span className="font-mono text-[10px] text-accent-blue">OPEN</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
