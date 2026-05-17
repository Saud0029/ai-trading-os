import { useCallback, useEffect, useState } from 'react'
import { api, type PerformanceAnalytics, type TimeWindow } from '@/lib/api'

interface Result {
  data: PerformanceAnalytics | null
  loading: boolean
  error: string | null
}

export function usePortfolioAnalytics(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<PerformanceAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.analytics(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics')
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
