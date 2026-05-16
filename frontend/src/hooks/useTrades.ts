import { useCallback, useEffect, useState } from 'react'
import { api, type Trade } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useTrades(limit = 20) {
  const [trades, setTrades] = useState<Trade[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setTrades(await api.trades.list({ limit }))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load trades')
    } finally {
      setLoading(false)
    }
  }, [limit])

  useEffect(() => {
    void fetch()
    return tradingWS.onMessage(data => {
      const msg = data as { event?: string }
      if (msg.event === 'trade.opened' || msg.event === 'trade.closed') {
        void fetch()
      }
    })
  }, [fetch])

  return { trades, loading, error, refetch: fetch }
}
