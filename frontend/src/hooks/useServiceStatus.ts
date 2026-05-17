import { useCallback, useEffect, useState } from 'react'
import { api, type OpsServiceStatus } from '@/lib/api'

interface UseServiceStatusResult {
  data: OpsServiceStatus[]
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useServiceStatus(intervalMs = 15_000): UseServiceStatusResult {
  const [data, setData] = useState<OpsServiceStatus[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.services()
      setData(result)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch services')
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
