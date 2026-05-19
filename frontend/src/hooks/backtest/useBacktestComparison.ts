import { useEffect, useState } from 'react'
import { api, BacktestComparisonResult } from '@/lib/api'

export function useBacktestComparison(idA: string | null, idB: string | null) {
  const [comparison, setComparison] = useState<BacktestComparisonResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!idA || !idB) {
      setComparison(null)
      return
    }
    let cancelled = false
    setLoading(true)
    api.backtest.compare(idA, idB)
      .then((data) => {
        if (!cancelled) {
          setComparison(data)
          setError(null)
        }
      })
      .catch((e) => {
        if (!cancelled) {
          setError(e instanceof Error ? e.message : 'Comparison failed')
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [idA, idB])

  return { comparison, loading, error }
}
