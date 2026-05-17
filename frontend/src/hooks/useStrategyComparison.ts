import { useCallback, useEffect, useState } from 'react'
import { api, type StrategyComparison, type TimeWindow } from '@/lib/api'

interface Result {
  data: StrategyComparison[]
  loading: boolean
  error: string | null
}

export function useStrategyComparison(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<StrategyComparison[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.strategyComparison(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load comparison')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
