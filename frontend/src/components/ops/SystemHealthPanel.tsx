import { CheckCircle, AlertTriangle, XCircle, Activity } from 'lucide-react'
import type { DetailedHealthResponse } from '@/lib/api'
import { api } from '@/lib/api'
import { useCallback, useEffect, useState } from 'react'

function statusColor(status: string): string {
  if (status === 'healthy' || status === 'ok') return 'text-accent-green'
  if (status === 'degraded') return 'text-yellow-400'
  return 'text-red-400'
}

function StatusIcon({ status }: { status: string }) {
  if (status === 'healthy' || status === 'ok')
    return <CheckCircle size={14} className="text-accent-green" />
  if (status === 'degraded')
    return <AlertTriangle size={14} className="text-yellow-400" />
  return <XCircle size={14} className="text-red-400" />
}

export function SystemHealthPanel() {
  const [data, setData] = useState<DetailedHealthResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const fetch = useCallback(async () => {
    try {
      const result = await api.ops.detailedHealth()
      setData(result)
    } catch {
      // keep stale data
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetch()
    const id = setInterval(fetch, 15_000)
    return () => clearInterval(id)
  }, [fetch])

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            System Health
          </span>
        </div>
        {data && (
          <span className={`font-mono text-xs font-bold uppercase ${statusColor(data.status)}`}>
            {data.status}
          </span>
        )}
      </div>

      {loading && !data ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : data ? (
        <div className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="bg-surface-900 rounded-lg p-3">
              <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider mb-1">
                Environment
              </div>
              <div className="text-slate-200 text-sm font-mono font-semibold capitalize">
                {data.environment}
              </div>
            </div>
            <div className="bg-surface-900 rounded-lg p-3">
              <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider mb-1">
                Active Alerts
              </div>
              <div
                className={`text-sm font-mono font-semibold ${data.active_alerts > 0 ? 'text-yellow-400' : 'text-accent-green'}`}
              >
                {data.active_alerts}
              </div>
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="text-slate-500 text-[10px] font-mono uppercase tracking-wider">
              Services
            </div>
            {data.services.map((svc) => (
              <div
                key={svc.name}
                className="flex items-center justify-between bg-surface-900 rounded-lg px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <StatusIcon status={svc.status} />
                  <span className="text-slate-300 text-xs font-mono capitalize">{svc.name}</span>
                </div>
                <div className="flex items-center gap-3">
                  {svc.latency_ms != null && (
                    <span className="text-slate-500 text-[10px] font-mono">
                      {svc.latency_ms}ms
                    </span>
                  )}
                  <span className={`text-[10px] font-mono font-semibold ${statusColor(svc.status)}`}>
                    {svc.status.toUpperCase()}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>
      ) : null}
    </div>
  )
}
