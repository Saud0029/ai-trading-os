import { useCallback, useEffect, useState } from 'react'
import { api, type DrawdownReport, type TimeWindow } from '@/lib/api'

interface Result {
  data: DrawdownReport | null
  loading: boolean
  error: string | null
}

export function useDrawdown(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<DrawdownReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.drawdown(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load drawdown')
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
