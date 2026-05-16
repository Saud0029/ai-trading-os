import { useEffect, useState, useCallback } from 'react'
import { api, type HealthResponse } from '@/lib/api'

interface UseHealthResult {
  data: HealthResponse | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useHealth(intervalMs = 10_000): UseHealthResult {
  const [data, setData] = useState<HealthResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      const result = await api.health()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Health check failed')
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
