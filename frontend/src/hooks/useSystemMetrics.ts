import { useCallback, useEffect, useState } from 'react'
import { api, type SystemMetrics } from '@/lib/api'

interface UseSystemMetricsResult {
  data: SystemMetrics | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useSystemMetrics(intervalMs = 10_000): UseSystemMetricsResult {
  const [data, setData] = useState<SystemMetrics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.metrics()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch metrics')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { data, loading, error, refetch }
}
