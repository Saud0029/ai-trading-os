import { useEffect, useState } from 'react'
import { api, Lesson } from '@/lib/api'

export function useLearningHistory(limit = 50, intervalMs = 30_000) {
  const [lessons, setLessons] = useState<Lesson[]>([])
  const [loading, setLoading] = useState(true)

  async function fetch() {
    try {
      const data = await api.ai.lessons(limit)
      setLessons(data)
    } catch {
      // keep stale
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, intervalMs)
    return () => clearInterval(id)
  }, [limit, intervalMs])

  return { lessons, loading, refetch: fetch }
}
