import { useCallback, useEffect, useState } from 'react'
import { api, type PnLSummary } from '@/lib/api'

interface UsePnLResult {
  data: PnLSummary | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function usePnL(intervalMs = 5_000): UsePnLResult {
  const [data, setData] = useState<PnLSummary | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.pnl.summary())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load PnL')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error, refetch: fetch }
}
