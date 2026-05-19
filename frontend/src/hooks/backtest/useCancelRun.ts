import { useCallback, useState } from 'react'
import { api } from '@/lib/api'

export function useCancelRun() {
  const [cancelling, setCancelling] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const cancel = useCallback(async (runId: string) => {
    setCancelling(runId)
    setError(null)
    try {
      await api.backtest.cancelRun(runId)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Cancel failed')
    } finally {
      setCancelling(null)
    }
  }, [])

  return { cancel, cancelling, error }
}
