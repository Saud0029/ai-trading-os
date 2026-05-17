import { useCallback, useEffect, useState } from 'react'
import { api, type ExposureReport } from '@/lib/api'

interface Result {
  data: ExposureReport | null
  loading: boolean
  error: string | null
}

export function useExposureData(intervalMs = 30_000): Result {
  const [data, setData] = useState<ExposureReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.exposure())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load exposure')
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
