import { useCallback, useEffect, useRef, useState } from 'react'
import { api, BacktestConfig } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export type RunStatus = 'idle' | 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface RunProgress {
  progress_percent: number
  completed_runs: number
  total_runs: number
  current_strategy: string | null
  current_window: number | null
}

export function useRunBacktest() {
  const [runId, setRunId] = useState<string | null>(null)
  const [status, setStatus] = useState<RunStatus>('idle')
  const [progress, setProgress] = useState<RunProgress | null>(null)
  const [error, setError] = useState<string | null>(null)
  const runIdRef = useRef<string | null>(null)

  const submit = useCallback(async (config: BacktestConfig) => {
    setStatus('pending')
    setProgress(null)
    setError(null)
    try {
      const { run_id } = await api.backtest.createRun(config)
      setRunId(run_id)
      runIdRef.current = run_id
      setStatus('running')
    } catch (e) {
      setStatus('failed')
      setError(e instanceof Error ? e.message : 'Failed to start backtest')
    }
  }, [])

  const reset = useCallback(() => {
    setRunId(null)
    setStatus('idle')
    setProgress(null)
    setError(null)
    runIdRef.current = null
  }, [])

  useEffect(() => {
    return tradingWS.onMessage((raw) => {
      if (!runIdRef.current) return
      try {
        const event = raw as {
          type: string
          data?: {
            run_id?: string
            progress_percent?: number
            completed_runs?: number
            total_runs?: number
            current_strategy?: string | null
            current_window?: number | null
            status?: RunStatus
          }
        }
        if (event.data?.run_id !== runIdRef.current) return

        if (event.type === 'backtest:progress') {
          setProgress({
            progress_percent: event.data.progress_percent ?? 0,
            completed_runs: event.data.completed_runs ?? 0,
            total_runs: event.data.total_runs ?? 0,
            current_strategy: event.data.current_strategy ?? null,
            current_window: event.data.current_window ?? null,
          })
        } else if (event.type === 'backtest:completed') {
          setStatus('completed')
          setProgress(null)
        } else if (event.type === 'backtest:status') {
          const s = event.data?.status
          if (s === 'failed' || s === 'cancelled') {
            setStatus(s)
          }
        }
      } catch {
        // ignore
      }
    })
  }, [])

  return { runId, status, progress, error, submit, reset }
}
