import type { Position } from '@/lib/api'

interface Props {
  positions: Position[]
  loading: boolean
}

function pnlColor(val: string): string {
  return parseFloat(val) >= 0 ? 'text-accent-green' : 'text-accent-red'
}

function sideTag(side: string) {
  return side === 'long' ? (
    <span className="tag bg-accent-green/10 text-accent-green border border-accent-green/20">L</span>
  ) : (
    <span className="tag bg-accent-red/10 text-accent-red border border-accent-red/20">S</span>
  )
}

export function PositionsTable({ positions, loading }: Props) {
  return (
    <div className="panel p-5 flex flex-col">
      <span className="panel-header block mb-4">Open Positions</span>

      {loading && positions.length === 0 && (
        <div className="space-y-1.5">
          {[1, 2].map(i => <div key={i} className="h-9 bg-surface-700 rounded animate-pulse" />)}
        </div>
      )}

      {!loading && positions.length === 0 && (
        <div className="flex flex-col items-center justify-center py-6 text-center">
          <span className="font-mono text-xs text-slate-600">No open positions</span>
        </div>
      )}

      {positions.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left">
            <thead>
              <tr className="border-b border-border-subtle">
                {['Symbol', 'Side', 'Qty', 'Entry', 'Current', 'Unreal. PnL'].map(h => (
                  <th key={h} className="pb-2 font-mono text-[10px] text-slate-600 uppercase tracking-wider pr-3">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {positions.map(p => (
                <tr key={p.id} className="border-b border-border-subtle/50 hover:bg-surface-700/30 transition-colors">
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-200">{p.symbol}</td>
                  <td className="py-2 pr-3">{sideTag(p.side)}</td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">
                    {parseFloat(p.quantity).toFixed(4)}
                  </td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">
                    {parseFloat(p.avg_entry_price).toFixed(2)}
                  </td>
                  <td className="py-2 pr-3 font-mono text-[12px] text-slate-300">
                    {parseFloat(p.current_price).toFixed(2)}
                  </td>
                  <td className={`py-2 font-mono text-[12px] font-medium ${pnlColor(p.unrealized_pnl)}`}>
                    {parseFloat(p.unrealized_pnl) >= 0 ? '+' : ''}
                    {parseFloat(p.unrealized_pnl).toFixed(2)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
