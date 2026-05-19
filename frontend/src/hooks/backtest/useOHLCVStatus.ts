import { useEffect, useState } from 'react'
import { api, OHLCVStatusResponse } from '@/lib/api'

export function useOHLCVStatus(
  symbol: string,
  timeframe: string,
  start: string,
  end: string,
) {
  const [status, setStatus] = useState<OHLCVStatusResponse | null>(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    if (!symbol || !timeframe || !start || !end) {
      setStatus(null)
      return
    }
    let cancelled = false
    const timer = setTimeout(() => {
      setLoading(true)
      api.backtest.ohlcvStatus(symbol, timeframe, start, end)
        .then((data) => {
          if (!cancelled) {
            setStatus(data)
          }
        })
        .catch(() => {
          if (!cancelled) setStatus(null)
        })
        .finally(() => {
          if (!cancelled) setLoading(false)
        })
    }, 500) // 500ms debounce
    return () => {
      cancelled = true
      clearTimeout(timer)
    }
  }, [symbol, timeframe, start, end])

  return { status, loading }
}
