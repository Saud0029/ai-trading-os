import { useCallback, useEffect, useState } from 'react'
import { api, type StrategyAllocation } from '@/lib/api'

interface Result {
  data: StrategyAllocation[]
  loading: boolean
  error: string | null
}

export function usePortfolioAllocation(intervalMs = 30_000): Result {
  const [data, setData] = useState<StrategyAllocation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.allocation())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load allocation')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
