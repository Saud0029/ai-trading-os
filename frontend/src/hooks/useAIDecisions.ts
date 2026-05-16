import { useCallback, useEffect, useState } from 'react'
import { api, AIDecision, DecisionFilters } from '@/lib/api'

export function useAIDecisions(filters?: DecisionFilters, intervalMs = 10_000) {
  const [items, setItems] = useState<AIDecision[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)

  const fetch = useCallback(async () => {
    try {
      const res = await api.ai.decisions(filters)
      setItems(res.items)
      setTotal(res.total)
    } catch {
      // keep stale data
    } finally {
      setLoading(false)
    }
  }, [JSON.stringify(filters)])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { items, total, loading, refetch: fetch }
}
