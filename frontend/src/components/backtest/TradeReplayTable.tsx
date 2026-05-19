import { useState } from 'react'
import { BacktestTradeRecord } from '@/lib/api'

interface Props {
  trades: BacktestTradeRecord[]
  onFilterChange?: (side: string | null, outcome: string | null) => void
}

function fmt(v: number, decimals = 2, prefix = '') {
  return `${prefix}${v.toFixed(decimals)}`
}

function fmtTs(ts: string) {
  return new Date(ts).toLocaleString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function TradeReplayTable({ trades, onFilterChange }: Props) {
  const [sideFilter, setSideFilter] = useState<string | null>(null)
  const [outcomeFilter, setOutcomeFilter] = useState<string | null>(null)
  const [page, setPage] = useState(0)
  const PAGE_SIZE = 20

  const filtered = trades.filter((t) => {
    if (sideFilter && t.side !== sideFilter) return false
    if (outcomeFilter === 'win' && !t.is_winner) return false
    if (outcomeFilter === 'loss' && t.is_winner) return false
    return true
  })

  const pageData = filtered.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE)
  const totalPages = Math.ceil(filtered.length / PAGE_SIZE)

  const handleSide = (v: string | null) => {
    setSideFilter(v)
    setPage(0)
    onFilterChange?.(v, outcomeFilter)
  }

  const handleOutcome = (v: string | null) => {
    setOutcomeFilter(v)
    setPage(0)
    onFilterChange?.(sideFilter, v)
  }

  return (
    <div className="panel flex flex-col overflow-hidden">
      <div className="flex items-center gap-3 px-4 py-2.5 border-b border-border-subtle">
        <span className="panel-header">Trade Replay</span>
        <span className="font-mono text-[10px] text-slate-600">{filtered.length} trades</span>
        <div className="ml-auto flex gap-1.5">
          {([null, 'long', 'short'] as Array<string | null>).map((v) => (
            <button
              key={v ?? 'all'}
              onClick={() => handleSide(v)}
              className={`px-2 py-0.5 rounded text-[9px] font-mono border transition-colors ${
                sideFilter === v
                  ? 'border-accent-blue text-accent-blue'
                  : 'border-border-subtle text-slate-500 hover:text-slate-300'
              }`}
            >
              {v ?? 'All'}
            </button>
          ))}
          {([null, 'win', 'loss'] as Array<string | null>).map((v) => (
            <button
              key={v ?? 'all-outcome'}
              onClick={() => handleOutcome(v)}
              className={`px-2 py-0.5 rounded text-[9px] font-mono border transition-colors ${
                outcomeFilter === v
                  ? v === 'win'
                    ? 'border-accent-green text-accent-green'
                    : v === 'loss'
                    ? 'border-accent-red text-accent-red'
                    : 'border-accent-blue text-accent-blue'
                  : 'border-border-subtle text-slate-500 hover:text-slate-300'
              }`}
            >
              {v ?? 'All'}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left">
          <thead>
            <tr className="border-b border-border-subtle">
              {['Entry', 'Exit', 'Side', 'Fill', 'Close', 'Size', 'PnL', 'Comm'].map((h) => (
                <th
                  key={h}
                  className="px-3 py-2 font-mono text-[9px] text-slate-600 uppercase tracking-wider whitespace-nowrap"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pageData.length === 0 ? (
              <tr>
                <td
                  colSpan={8}
                  className="px-3 py-6 text-center font-mono text-[11px] text-slate-600"
                >
                  No trades
                </td>
              </tr>
            ) : (
              pageData.map((t, i) => (
                <tr
                  key={i}
                  className={`border-b border-border-subtle/30 hover:bg-white/5 ${
                    t.is_winner ? 'bg-accent-green/3' : 'bg-accent-red/3'
                  }`}
                >
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-400 whitespace-nowrap">
                    {fmtTs(t.entry_time)}
                  </td>
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-400 whitespace-nowrap">
                    {t.exit_time ? fmtTs(t.exit_time) : '—'}
                  </td>
                  <td
                    className={`px-3 py-2 font-mono text-[10px] ${
                      t.side === 'long' ? 'text-accent-green' : 'text-accent-red'
                    }`}
                  >
                    {t.side}
                  </td>
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-300">
                    ${fmt(t.fill_price)}
                  </td>
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-300">
                    {t.exit_price ? `$${fmt(t.exit_price)}` : '—'}
                  </td>
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-300">
                    {fmt(t.size, 4)}
                  </td>
                  <td
                    className={`px-3 py-2 font-mono text-[11px] font-medium ${
                      t.pnl >= 0 ? 'text-accent-green' : 'text-accent-red'
                    }`}
                  >
                    {t.pnl >= 0 ? '+' : ''}${fmt(t.pnl)}
                  </td>
                  <td className="px-3 py-2 font-mono text-[10px] text-slate-500">
                    ${fmt(t.commission)}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {totalPages > 1 && (
        <div className="flex items-center justify-between px-4 py-2 border-t border-border-subtle">
          <span className="font-mono text-[10px] text-slate-600">
            Page {page + 1} of {totalPages}
          </span>
          <div className="flex gap-1">
            <button
              disabled={page === 0}
              onClick={() => setPage((p) => p - 1)}
              className="px-2 py-0.5 rounded text-[10px] font-mono border border-border-subtle text-slate-400 disabled:opacity-30 hover:text-slate-200"
            >
              ←
            </button>
            <button
              disabled={page >= totalPages - 1}
              onClick={() => setPage((p) => p + 1)}
              className="px-2 py-0.5 rounded text-[10px] font-mono border border-border-subtle text-slate-400 disabled:opacity-30 hover:text-slate-200"
            >
              →
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
