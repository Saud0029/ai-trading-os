import { Server, CheckCircle, AlertTriangle, XCircle, HelpCircle } from 'lucide-react'
import { useServiceStatus } from '@/hooks/useServiceStatus'
import type { OpsServiceStatusValue } from '@/lib/api'

function StatusIcon({ status }: { status: OpsServiceStatusValue }) {
  switch (status) {
    case 'ok':
      return <CheckCircle size={12} className="text-accent-green flex-shrink-0" />
    case 'degraded':
      return <AlertTriangle size={12} className="text-yellow-400 flex-shrink-0" />
    case 'error':
      return <XCircle size={12} className="text-red-400 flex-shrink-0" />
    default:
      return <HelpCircle size={12} className="text-slate-500 flex-shrink-0" />
  }
}

function statusBadgeClass(status: OpsServiceStatusValue): string {
  switch (status) {
    case 'ok':
      return 'text-accent-green bg-accent-green/10 border-accent-green/20'
    case 'degraded':
      return 'text-yellow-400 bg-yellow-400/10 border-yellow-400/20'
    case 'error':
      return 'text-red-400 bg-red-400/10 border-red-400/20'
    default:
      return 'text-slate-500 bg-slate-500/10 border-slate-500/20'
  }
}

export function ServiceStatusPanel() {
  const { data, loading, error } = useServiceStatus(15_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center gap-2">
        <Server size={14} className="text-accent-blue" />
        <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          Service Status
        </span>
      </div>

      {loading && data.length === 0 ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : error ? (
        <div className="text-red-400 text-xs font-mono">{error}</div>
      ) : (
        <div className="space-y-2">
          {data.map((svc) => (
            <div
              key={svc.name}
              className="flex items-center justify-between bg-surface-900 rounded-lg px-3 py-2.5"
            >
              <div className="flex items-center gap-2 min-w-0">
                <StatusIcon status={svc.status} />
                <span className="text-slate-200 text-xs font-mono font-medium capitalize truncate">
                  {svc.name}
                </span>
              </div>
              <div className="flex items-center gap-2 flex-shrink-0">
                {svc.latency_ms != null && (
                  <span className="text-slate-500 text-[10px] font-mono">
                    {svc.latency_ms}ms
                  </span>
                )}
                <span
                  className={`text-[10px] font-mono font-semibold px-1.5 py-0.5 rounded border ${statusBadgeClass(svc.status)}`}
                >
                  {svc.status.toUpperCase()}
                </span>
              </div>
            </div>
          ))}
          {data.length === 0 && (
            <div className="text-slate-600 text-xs font-mono">No services found</div>
          )}
        </div>
      )}
    </div>
  )
}
