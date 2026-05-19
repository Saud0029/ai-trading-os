import { X } from 'lucide-react'
import { BacktestRunSummary } from '@/lib/api'
import { RunProgressBar } from './RunProgressBar'

interface Props {
  runs: BacktestRunSummary[]
  loading: boolean
  selectedIds: string[]
  onSelect: (id: string, multi: boolean) => void
  onTagFilter: (tag: string) => void
  activeTag: string | null
}

function StatusBadge({ status }: { status: BacktestRunSummary['status'] }) {
  const colors: Record<string, string> = {
    pending: 'text-amber-400',
    running: 'text-accent-blue',
    completed: 'text-accent-green',
    failed: 'text-accent-red',
    cancelled: 'text-slate-500',
  }
  return <span className={`font-mono text-[10px] ${colors[status] ?? 'text-slate-500'}`}>{status}</span>
}

function fmt(v: number | null | undefined, decimals = 2, suffix = '') {
  if (v == null) return '—'
  return `${v >= 0 ? '+' : ''}${v.toFixed(decimals)}${suffix}`
}

export function BacktestRunList({ runs, loading, selectedIds, onSelect, onTagFilter, activeTag }: Props) {
  if (loading) {
    return (
      <div className="panel p-4 flex items-center justify-center h-32">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  const allTags = Array.from(new Set(runs.flatMap((r) => r.tags)))

  return (
    <div className="panel flex flex-col overflow-hidden">
      {/* Tag filter chips */}
      {allTags.length > 0 && (
        <div className="flex flex-wrap gap-1.5 px-4 pt-3 pb-2 border-b border-border-subtle">
          {allTags.map((tag) => (
            <button
              key={tag}
              onClick={() => onTagFilter(tag)}
              className={`px-2 py-0.5 rounded-full text-[10px] font-mono border transition-colors ${
                activeTag === tag
                  ? 'border-accent-blue text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-500 hover:text-slate-300'
              }`}
            >
              {tag}
            </button>
          ))}
          {activeTag && (
            <button onClick={() => onTagFilter('')} className="text-slate-600 hover:text-slate-400 ml-0.5">
              <X size={10} />
            </button>
          )}
        </div>
      )}

      {/* Table header */}
      <div className="grid grid-cols-[1fr_80px_70px_80px_80px_80px] gap-2 px-4 py-2 border-b border-border-subtle">
        {['Name', 'Type', 'Status', 'Return', 'Sharpe', 'DD'].map((h) => (
          <span key={h} className="font-mono text-[9px] text-slate-600 uppercase tracking-wider">{h}</span>
        ))}
      </div>

      {/* Rows */}
      <div className="flex-1 overflow-y-auto">
        {runs.length === 0 ? (
          <div className="flex items-center justify-center h-24">
            <span className="font-mono text-[11px] text-slate-700">No backtest runs yet</span>
          </div>
        ) : (
          runs.map((run) => {
            const isSelected = selectedIds.includes(run.id)
            const isPositive = (run.net_return_pct ?? 0) >= 0
            return (
              <div key={run.id} className="flex flex-col">
                <div
                  onClick={(e) => onSelect(run.id, e.ctrlKey || e.metaKey)}
                  className={`grid grid-cols-[1fr_80px_70px_80px_80px_80px] gap-2 px-4 py-2.5 cursor-pointer border-b border-border-subtle/50 transition-colors ${
                    isSelected
                      ? 'bg-accent-blue/10 border-l-2 border-l-accent-blue'
                      : isPositive && run.status === 'completed'
                      ? 'hover:bg-accent-green/5'
                      : run.status === 'completed'
                      ? 'hover:bg-accent-red/5'
                      : 'hover:bg-white/5'
                  }`}
                >
                  <div className="min-w-0">
                    <p className="font-mono text-[11px] text-slate-200 truncate">{run.run_name || run.id.slice(0, 8)}</p>
                    {run.tags.length > 0 && (
                      <p className="font-mono text-[9px] text-slate-600 truncate">{run.tags.join(', ')}</p>
                    )}
                  </div>
                  <span className="font-mono text-[10px] text-slate-400 self-center">{run.run_type}</span>
                  <StatusBadge status={run.status} />
                  <span className={`font-mono text-[11px] self-center ${isPositive ? 'text-accent-green' : 'text-accent-red'}`}>
                    {fmt(run.net_return_pct, 1, '%')}
                  </span>
                  <span className="font-mono text-[11px] self-center text-slate-300">{fmt(run.sharpe_ratio, 2)}</span>
                  <span className="font-mono text-[11px] self-center text-amber-400">{fmt(run.max_drawdown_pct, 1, '%')}</span>
                </div>
                {run.status === 'running' && (
                  <div className="px-4 py-1 bg-surface/50">
                    <RunProgressBar runId={run.id} />
                  </div>
                )}
              </div>
            )
          })
        )}
      </div>
    </div>
  )
}
