import { ServiceRow } from './ServiceRow'
import type { HealthResponse } from '@/lib/api'

interface Props {
  health: HealthResponse | null
  loading: boolean
  error: string | null
}

export function SystemStatusPanel({ health, loading, error }: Props) {
  return (
    <div className="panel p-5 animate-fade-in">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Infrastructure</span>
        {health && (
          <span className="font-mono text-[10px] text-slate-600">
            v{health.version}
          </span>
        )}
      </div>

      {loading && !health && (
        <div className="space-y-2">
          {['PostgreSQL', 'Redis'].map(name => (
            <div key={name} className="h-10 rounded-lg bg-surface-700 border border-border-subtle animate-pulse" />
          ))}
        </div>
      )}

      {error && !health && (
        <p className="font-mono text-xs text-accent-red py-2">{error}</p>
      )}

      {health && (
        <div className="space-y-1.5">
          <ServiceRow name="PostgreSQL" health={health.services.postgres} />
          <ServiceRow name="Redis" health={health.services.redis} />
        </div>
      )}
    </div>
  )
}
