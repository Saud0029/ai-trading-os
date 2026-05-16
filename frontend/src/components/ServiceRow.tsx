import { StatusDot } from './StatusDot'
import type { ServiceHealth } from '@/lib/api'

interface Props {
  name: string
  health: ServiceHealth | undefined
}

export function ServiceRow({ name, health }: Props) {
  const status = health?.status ?? 'unknown'

  return (
    <div className="flex items-center justify-between py-2.5 px-3 rounded-lg bg-surface-700 border border-border-subtle">
      <div className="flex items-center gap-2.5">
        <StatusDot status={status} />
        <span className="font-mono text-[13px] text-slate-300">{name}</span>
      </div>
      <div className="flex items-center gap-3">
        {health?.latency_ms != null && (
          <span className="font-mono text-[11px] text-slate-500">
            {health.latency_ms.toFixed(1)} ms
          </span>
        )}
        {health?.error && (
          <span className="font-mono text-[11px] text-accent-red max-w-[180px] truncate">
            {health.error}
          </span>
        )}
        <span
          className={`font-mono text-[11px] capitalize ${
            status === 'ok'
              ? 'text-accent-green'
              : status === 'error'
              ? 'text-accent-red'
              : status === 'degraded'
              ? 'text-accent-amber'
              : 'text-slate-600'
          }`}
        >
          {status}
        </span>
      </div>
    </div>
  )
}
