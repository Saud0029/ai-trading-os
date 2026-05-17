import { useCallback, useEffect, useState } from 'react'
import { api, type Alert } from '@/lib/api'

interface UseAlertsResult {
  alerts: Alert[]
  loading: boolean
  error: string | null
  acknowledge: (id: string) => Promise<void>
  refetch: () => void
}

export function useAlerts(intervalMs = 15_000): UseAlertsResult {
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.alerts()
      setAlerts(result.alerts)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch alerts')
    } finally {
      setLoading(false)
    }
  }, [])

  const acknowledge = useCallback(
    async (id: string) => {
      await api.ops.acknowledgeAlert(id)
      setAlerts((prev) =>
        prev.map((a) => (a.id === id ? { ...a, acknowledged: true } : a)),
      )
    },
    [],
  )

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { alerts, loading, error, acknowledge, refetch }
}
