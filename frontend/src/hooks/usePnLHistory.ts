import { useEffect, useState } from 'react'

import { api, PnLHistoryResponse } from '@/lib/api'

export function usePnLHistory(days = 30, intervalMs = 30_000) {
  const [data, setData] = useState<PnLHistoryResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false

    const load = async () => {
      try {
        const result = await api.pnl.history(days)
        if (!cancelled) {
          setData(result)
          setError(null)
        }
      } catch (err) {
        if (!cancelled) setError(String(err))
      } finally {
        if (!cancelled) setLoading(false)
      }
    }

    load()
    const id = setInterval(load, intervalMs)
    return () => {
      cancelled = true
      clearInterval(id)
    }
  }, [days, intervalMs])

  return { data, loading, error }
}
