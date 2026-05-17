import { useCallback, useEffect, useState } from 'react'
import { api, type LogEntry } from '@/lib/api'

interface UseLogsResult {
  entries: LogEntry[]
  totalBuffered: number
  bufferCapacity: number
  loading: boolean
  error: string | null
  refetch: () => void
}

export function useLogs(
  params?: { limit?: number; level?: string },
  intervalMs = 5_000,
): UseLogsResult {
  const [entries, setEntries] = useState<LogEntry[]>([])
  const [totalBuffered, setTotalBuffered] = useState(0)
  const [bufferCapacity, setBufferCapacity] = useState(500)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refetch = useCallback(async () => {
    try {
      const result = await api.ops.logs(params)
      setEntries(result.entries)
      setTotalBuffered(result.total_buffered)
      setBufferCapacity(result.buffer_capacity)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch logs')
    } finally {
      setLoading(false)
    }
  }, [params?.limit, params?.level])

  useEffect(() => {
    refetch()
    const id = setInterval(refetch, intervalMs)
    return () => clearInterval(id)
  }, [refetch, intervalMs])

  return { entries, totalBuffered, bufferCapacity, loading, error, refetch }
}
