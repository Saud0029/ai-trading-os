import { useCallback, useEffect, useRef, useState } from 'react'
import { api, AllIntegrationsStatus } from '@/lib/api'

export function useIntegrations(pollMs = 5_000) {
  const [data, setData] = useState<AllIntegrationsStatus | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const timer = useRef<ReturnType<typeof setInterval> | null>(null)

  const fetch = useCallback(async () => {
    try {
      const result = await api.integrations.status()
      setData(result)
      setError(null)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Failed to fetch integration status')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetch()
    timer.current = setInterval(fetch, pollMs)
    return () => {
      if (timer.current) clearInterval(timer.current)
    }
  }, [fetch, pollMs])

  return { data, loading, error, refetch: fetch }
}
