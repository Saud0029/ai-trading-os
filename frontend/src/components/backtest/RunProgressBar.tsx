import { useEffect, useState } from 'react'
import { X } from 'lucide-react'
import { useCancelRun } from '@/hooks/backtest/useCancelRun'
import { tradingWS } from '@/lib/ws'

interface Progress {
  progress_percent: number
  completed_runs: number
  total_runs: number
  current_strategy: string | null
  current_window: number | null
}

interface BacktestProgressEvent {
  type: string
  data?: {
    run_id?: string
    progress_percent?: number
    completed_runs?: number
    total_runs?: number
    current_strategy?: string | null
    current_window?: number | null
  }
}

interface Props {
  runId: string
}

export function RunProgressBar({ runId }: Props) {
  const [progress, setProgress] = useState<Progress | null>(null)
  const { cancel, cancelling } = useCancelRun()

  useEffect(() => {
    const unsub = tradingWS.onMessage((raw: unknown) => {
      try {
        const event = raw as BacktestProgressEvent
        if (event.type === 'backtest:progress' && event.data?.run_id === runId) {
          setProgress({
            progress_percent: event.data.progress_percent ?? 0,
            completed_runs: event.data.completed_runs ?? 0,
            total_runs: event.data.total_runs ?? 0,
            current_strategy: event.data.current_strategy ?? null,
            current_window: event.data.current_window ?? null,
          })
        }
      } catch { /* ignore */ }
    })
    return unsub
  }, [runId])

  const pct = progress?.progress_percent ?? 0

  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 h-1 bg-surface rounded-full overflow-hidden">
        <div
          className="h-full bg-accent-blue rounded-full transition-all duration-300"
          style={{ width: `${pct}%` }}
        />
      </div>
      <span className="font-mono text-[9px] text-slate-500 min-w-[32px] text-right">{pct.toFixed(0)}%</span>
      {progress && (
        <span className="font-mono text-[9px] text-slate-600">
          {progress.current_strategy || ''}
          {progress.current_window != null ? ` w${progress.current_window}` : ''}
        </span>
      )}
      <button
        onClick={() => cancel(runId)}
        disabled={cancelling === runId}
        className="text-slate-600 hover:text-accent-red transition-colors"
        title="Cancel run"
      >
        <X size={10} />
      </button>
    </div>
  )
}
