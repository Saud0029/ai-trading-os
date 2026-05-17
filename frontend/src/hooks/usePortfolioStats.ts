import { useCallback, useEffect, useState } from 'react'
import { api, type TradeStatistics, type TimeWindow } from '@/lib/api'

interface Result {
  data: TradeStatistics | null
  loading: boolean
  error: string | null
}

export function usePortfolioStats(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<TradeStatistics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.stats(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load stats')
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
