import { useEffect, useState } from 'react'
import { api, AgentStatus } from '@/lib/api'
import { tradingWS } from '@/lib/ws'

export function useAgentStatus() {
  const [agents, setAgents] = useState<AgentStatus[]>([])
  const [watchdogHealthy, setWatchdogHealthy] = useState(true)
  const [loading, setLoading] = useState(true)

  async function fetchAll() {
    try {
      const res = await api.ai.agentsStatus()
      setAgents(res.agents)
      setWatchdogHealthy(res.watchdog_healthy)
    } catch {
      // keep stale
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchAll()

    // Merge live heartbeat updates from WebSocket
    const unsub = tradingWS.onMessage((msg) => {
      const m = msg as Record<string, unknown>
      if (m?.event !== 'ai:agent_status') return
      const updated = m?.data as AgentStatus | undefined
      if (!updated?.agent_name) return
      setAgents((prev) =>
        prev.map((a) => (a.agent_name === updated.agent_name ? { ...a, ...updated } : a))
      )
    })

    return unsub
  }, [])

  return { agents, watchdogHealthy, loading, refetch: fetchAll }
}
