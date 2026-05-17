import { Bell, CheckCheck, AlertTriangle, AlertOctagon, Info } from 'lucide-react'
import { useAlerts } from '@/hooks/useAlerts'
import type { AlertSeverity } from '@/lib/api'

function SeverityIcon({ severity }: { severity: AlertSeverity }) {
  switch (severity) {
    case 'critical':
      return <AlertOctagon size={13} className="text-red-400 flex-shrink-0" />
    case 'warning':
      return <AlertTriangle size={13} className="text-yellow-400 flex-shrink-0" />
    default:
      return <Info size={13} className="text-accent-blue flex-shrink-0" />
  }
}

function severityBorderClass(severity: AlertSeverity): string {
  switch (severity) {
    case 'critical':
      return 'border-l-red-500'
    case 'warning':
      return 'border-l-yellow-400'
    default:
      return 'border-l-accent-blue'
  }
}

export function AlertCenter() {
  const { alerts, loading, acknowledge } = useAlerts(15_000)

  const unacknowledged = alerts.filter((a) => !a.acknowledged)
  const acknowledged = alerts.filter((a) => a.acknowledged)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Bell size={14} className="text-accent-blue" />
          <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
            Alert Center
          </span>
        </div>
        <div className="flex items-center gap-1.5">
          {unacknowledged.length > 0 && (
            <span className="bg-red-500/20 text-red-400 border border-red-500/30 text-[10px] font-mono font-bold px-1.5 py-0.5 rounded">
              {unacknowledged.length} active
            </span>
          )}
          {alerts.length === 0 && !loading && (
            <span className="text-accent-green text-[10px] font-mono">All clear</span>
          )}
        </div>
      </div>

      {loading && alerts.length === 0 ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : alerts.length === 0 ? (
        <div className="flex items-center gap-2 bg-accent-green/5 border border-accent-green/20 rounded-lg px-3 py-3">
          <CheckCheck size={14} className="text-accent-green" />
          <span className="text-accent-green text-xs font-mono">No active alerts — system nominal</span>
        </div>
      ) : (
        <div className="space-y-2">
          {unacknowledged.map((alert) => (
            <div
              key={alert.id}
              className={`bg-surface-900 rounded-lg border-l-2 ${severityBorderClass(alert.severity)} px-3 py-2.5 flex items-start justify-between gap-3`}
            >
              <div className="flex items-start gap-2 min-w-0">
                <SeverityIcon severity={alert.severity} />
                <div className="min-w-0">
                  <div className="text-slate-200 text-xs font-mono font-semibold truncate">
                    {alert.title}
                  </div>
                  <div className="text-slate-500 text-[10px] font-mono mt-0.5 truncate">
                    {alert.message}
                  </div>
                  <div className="text-slate-600 text-[10px] font-mono mt-0.5">
                    {new Date(alert.fired_at).toLocaleTimeString()}
                  </div>
                </div>
              </div>
              <button
                onClick={() => acknowledge(alert.id)}
                className="text-slate-600 hover:text-slate-300 transition-colors flex-shrink-0 text-[10px] font-mono border border-border-subtle rounded px-1.5 py-0.5"
              >
                ack
              </button>
            </div>
          ))}
          {acknowledged.length > 0 && (
            <div className="text-slate-600 text-[10px] font-mono pl-1">
              +{acknowledged.length} acknowledged
            </div>
          )}
        </div>
      )}
    </div>
  )
}
