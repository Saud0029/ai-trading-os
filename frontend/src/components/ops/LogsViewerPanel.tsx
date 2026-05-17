import { useState } from 'react'
import { FileText, RefreshCw } from 'lucide-react'
import { useLogs } from '@/hooks/useLogs'

const LEVELS = ['all', 'info', 'warning', 'error', 'debug'] as const
type LevelFilter = (typeof LEVELS)[number]

function levelColor(level: string): string {
  const l = level.toLowerCase()
  if (l === 'error' || l === 'critical') return 'text-red-400'
  if (l === 'warning' || l === 'warn') return 'text-yellow-400'
  if (l === 'debug') return 'text-slate-500'
  return 'text-slate-400'
}

export function LogsViewerPanel() {
  const [levelFilter, setLevelFilter] = useState<LevelFilter>('all')
  const params =
    levelFilter === 'all' ? { limit: 100 } : { limit: 100, level: levelFilter }
  const { entries, totalBuffered, bufferCapacity, loading, refetch } = useLogs(params, 5_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Log Viewer
          </span>
          <span className="text-slate-600 text-[10px] font-mono">
            {totalBuffered}/{bufferCapacity}
          </span>
        </div>
        <div className="flex items-center gap-2">
          <div className="flex items-center gap-1">
            {LEVELS.map((lvl) => (
              <button
                key={lvl}
                onClick={() => setLevelFilter(lvl)}
                className={`text-[10px] font-mono px-2 py-0.5 rounded transition-colors ${
                  levelFilter === lvl
                    ? 'bg-accent-blue/20 text-accent-blue border border-accent-blue/30'
                    : 'text-slate-600 hover:text-slate-400'
                }`}
              >
                {lvl}
              </button>
            ))}
          </div>
          <button
            onClick={refetch}
            className="text-slate-600 hover:text-slate-300 transition-colors"
          >
            <RefreshCw size={12} />
          </button>
        </div>
      </div>

      <div className="bg-surface-950 rounded-lg border border-border-subtle overflow-hidden">
        <div className="max-h-72 overflow-y-auto font-mono text-[11px] divide-y divide-border-subtle/50">
          {loading && entries.length === 0 ? (
            <div className="px-3 py-2 text-slate-600">Loading…</div>
          ) : entries.length === 0 ? (
            <div className="px-3 py-2 text-slate-600">No log entries</div>
          ) : (
            [...entries].reverse().map((entry, idx) => (
              <div key={idx} className="flex gap-2 px-3 py-1.5 hover:bg-surface-900/50">
                <span className="text-slate-600 flex-shrink-0 w-[160px] truncate">
                  {entry.timestamp.slice(0, 19).replace('T', ' ')}
                </span>
                <span
                  className={`flex-shrink-0 w-[55px] font-semibold uppercase ${levelColor(entry.level)}`}
                >
                  {entry.level.slice(0, 5)}
                </span>
                <span className="text-slate-400 truncate">{entry.message}</span>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  )
}
