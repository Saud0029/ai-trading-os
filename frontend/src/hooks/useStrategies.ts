import { useCallback, useEffect, useState } from 'react'
import { api, type StrategyMetrics } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useStrategies(intervalMs = 8_000) {
  const [strategies, setStrategies] = useState<StrategyMetrics[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setStrategies(await api.strategies.list())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load strategies')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    const unsub = tradingWS.onMessage(data => {
      const msg = data as { event?: string }
      if (msg.event?.startsWith('strategy.')) void fetch()
    })
    return () => {
      clearInterval(id)
      unsub()
    }
  }, [fetch, intervalMs])

  return { strategies, loading, error, refetch: fetch }
}
