import { useEffect, useState } from 'react'
import { api, RiskSnapshot } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useRisk(intervalMs = 8_000) {
  const [data, setData] = useState<RiskSnapshot | null>(null)
  const [loading, setLoading] = useState(true)

  async function fetch() {
    try {
      const snapshot = await api.risk.snapshot()
      setData(snapshot)
    } catch {
      // keep stale data on error
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, intervalMs)

    const unsub = tradingWS.onMessage((msg) => {
      const event = (msg as Record<string, unknown>)?.event
      if (typeof event === 'string' && event.startsWith('risk.')) {
        fetch()
      }
    })

    return () => {
      clearInterval(id)
      unsub()
    }
  }, [intervalMs])

  return { data, loading, refetch: fetch }
}
