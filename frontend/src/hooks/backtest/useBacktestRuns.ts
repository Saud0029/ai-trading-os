import { useCallback, useEffect, useState } from 'react'
import { api, BacktestRunFilters, BacktestRunSummary } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useBacktestRuns(filters?: BacktestRunFilters) {
  const [runs, setRuns] = useState<BacktestRunSummary[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchRuns = useCallback(async () => {
    try {
      setLoading(true)
      const data = await api.backtest.listRuns(filters)
      setRuns(data)
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to load runs')
    } finally {
      setLoading(false)
    }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify(filters)])

  useEffect(() => {
    void fetchRuns()
  }, [fetchRuns])

  useEffect(() => {
    return tradingWS.onMessage((raw) => {
      try {
        const event = raw as { type: string; data?: { run_id?: string; status?: BacktestRunSummary['status'] } }
        if (event.type === 'backtest:status' && event.data?.run_id) {
          setRuns((prev) =>
            prev.map((r) =>
              r.id === event.data!.run_id
                ? { ...r, status: event.data!.status! }
                : r,
            ),
          )
        }
        if (event.type === 'backtest:completed' && event.data?.run_id) {
          void fetchRuns()
        }
      } catch {
        // ignore parse errors
      }
    })
  }, [fetchRuns])

  return { runs, loading, error, refetch: fetchRuns }
}
