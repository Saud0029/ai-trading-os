import { useCallback, useEffect, useState } from 'react'
import { api, type Position } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function usePositions() {
  const [positions, setPositions] = useState<Position[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setPositions(await api.positions.list())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load positions')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    return tradingWS.onMessage(() => {
      void fetch()
    })
  }, [fetch])

  return { positions, loading, error, refetch: fetch }
}
