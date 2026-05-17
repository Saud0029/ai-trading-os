import { useCallback, useEffect, useState } from 'react'
import { api, type PortfolioOverview, type TimeWindow } from '@/lib/api'

interface Result {
  data: PortfolioOverview | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function usePortfolioOverview(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<PortfolioOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.overview(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load portfolio')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error, refetch: fetch }
}
