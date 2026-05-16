import { ModeBadge } from './ModeBadge'
import { StatusDot } from './StatusDot'
import type { ServiceStatus } from '@/lib/api'

interface Props {
  mode: 'paper' | 'live' | undefined
  systemStatus: ServiceStatus
  wsConnected: boolean
}

export function TopBar({ mode, systemStatus, wsConnected }: Props) {
  return (
    <header className="h-12 flex items-center justify-between px-6 border-b border-border-subtle bg-surface-900">
      <div className="flex items-center gap-3">
        <div className="w-6 h-6 rounded bg-accent-blue/20 border border-accent-blue/30 flex items-center justify-center">
          <span className="text-accent-blue text-xs font-bold font-mono">AI</span>
        </div>
        <span className="font-mono text-sm font-semibold text-slate-200 tracking-wide">
          Trading OS
        </span>
      </div>

      <div className="flex items-center gap-4">
        <div className="flex items-center gap-1.5">
          <StatusDot
            status={wsConnected ? 'ok' : 'error'}
            size="sm"
          />
          <span className="font-mono text-[11px] text-slate-500">
            {wsConnected ? 'WS' : 'WS offline'}
          </span>
        </div>

        <div className="w-px h-4 bg-border-subtle" />

        <div className="flex items-center gap-1.5">
          <StatusDot status={systemStatus} size="sm" />
          <span className="font-mono text-[11px] text-slate-500 capitalize">{systemStatus}</span>
        </div>

        <div className="w-px h-4 bg-border-subtle" />

        <ModeBadge mode={mode} />
      </div>
    </header>
  )
}
