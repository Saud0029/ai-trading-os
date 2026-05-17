import {
  Activity,
  AlertTriangle,
  CheckCircle,
  Link2,
  Loader,
  MessageSquare,
  Radio,
  TrendingUp,
  XCircle,
  Webhook,
} from 'lucide-react'

import { useIntegrations } from '@/hooks/useIntegrations'
import { IntegrationStatus } from '@/lib/api'

type ConnectionState = 'connected' | 'disconnected' | 'connecting' | 'error' | 'disabled'

function StateIcon({ state }: { state: ConnectionState }) {
  if (state === 'connected') return <CheckCircle size={12} className="text-accent-green" />
  if (state === 'connecting') return <Loader size={12} className="text-accent-blue animate-spin" />
  if (state === 'error') return <AlertTriangle size={12} className="text-yellow-400" />
  if (state === 'disabled') return <XCircle size={12} className="text-slate-600" />
  return <XCircle size={12} className="text-red-400" />
}

function stateBadgeClass(state: ConnectionState): string {
  switch (state) {
    case 'connected':    return 'bg-accent-green/10 text-accent-green'
    case 'connecting':   return 'bg-accent-blue/10 text-accent-blue'
    case 'error':        return 'bg-yellow-500/10 text-yellow-400'
    case 'disabled':     return 'bg-surface-800 text-slate-600'
    default:             return 'bg-surface-800 text-slate-500'
  }
}

function stateBorderClass(state: ConnectionState): string {
  switch (state) {
    case 'connected':    return 'border-accent-green/20'
    case 'connecting':   return 'border-accent-blue/20'
    case 'error':        return 'border-yellow-500/40'
    case 'disabled':     return 'border-surface-700'
    default:             return 'border-surface-700'
  }
}

function integrationIcon(name: string) {
  if (name === 'binance') return <TrendingUp size={13} className="text-yellow-400" />
  if (name === 'tradingview') return <Webhook size={13} className="text-accent-blue" />
  if (name === 'telegram') return <MessageSquare size={13} className="text-accent-blue" />
  return <Link2 size={13} className="text-slate-400" />
}

function fmtEventTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  const ago = (Date.now() - d.getTime()) / 1000
  if (ago < 60) return `${ago.toFixed(0)}s ago`
  if (ago < 3600) return `${(ago / 60).toFixed(1)}m ago`
  return `${(ago / 3600).toFixed(1)}h ago`
}

function IntegrationCard({ integration }: { integration: IntegrationStatus }) {
  const state = integration.state as ConnectionState
  return (
    <div
      className={`rounded-lg border ${stateBorderClass(state)} bg-surface-900 p-3 space-y-2`}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <StateIcon state={state} />
          {integrationIcon(integration.name)}
          <span className="font-mono text-[12px] font-semibold text-slate-200 capitalize">
            {integration.name}
          </span>
        </div>
        <span className={`font-mono text-[10px] uppercase px-1.5 py-0.5 rounded ${stateBadgeClass(state)}`}>
          {state}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-x-3 gap-y-0.5">
        <span className="font-mono text-[10px] text-slate-500">type</span>
        <span className="font-mono text-[10px] text-slate-400">{integration.integration_type}</span>

        <span className="font-mono text-[10px] text-slate-500">events</span>
        <span className="font-mono text-[10px] text-slate-400">{integration.events_received}</span>

        <span className="font-mono text-[10px] text-slate-500">last event</span>
        <span className="font-mono text-[10px] text-slate-400">
          {fmtEventTime(integration.last_event_at)}
        </span>

        {integration.latency_ms != null && (
          <>
            <span className="font-mono text-[10px] text-slate-500">latency</span>
            <span className="font-mono text-[10px] text-slate-400">{integration.latency_ms}ms</span>
          </>
        )}

        {integration.reconnect_count > 0 && (
          <>
            <span className="font-mono text-[10px] text-slate-500">reconnects</span>
            <span className="font-mono text-[10px] text-yellow-400">{integration.reconnect_count}</span>
          </>
        )}
      </div>

      {integration.error && (
        <p className="font-mono text-[9px] text-red-400 truncate">{integration.error}</p>
      )}
    </div>
  )
}

export function IntegrationStatusPanel() {
  const { data, loading } = useIntegrations(5_000)

  const allOk = data?.integrations.every(
    (i) => i.state === 'connected' || i.state === 'disabled',
  ) ?? false

  return (
    <div className="panel">
      <div className="panel-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity size={14} className="text-accent-blue" />
          <span className="panel-title">Integrations</span>
        </div>
        <div className="flex items-center gap-3">
          {data && (
            <div className="flex items-center gap-1.5">
              <Radio
                size={10}
                className={data.market_feed_active ? 'text-accent-green animate-pulse' : 'text-slate-600'}
              />
              <span className="font-mono text-[10px] text-slate-500">
                {data.market_feed_active ? 'market feed live' : 'market feed off'}
              </span>
            </div>
          )}
          <span
            className={`font-mono text-[10px] uppercase px-1.5 py-0.5 rounded ${
              allOk ? 'bg-accent-green/10 text-accent-green' : 'bg-yellow-500/10 text-yellow-400'
            }`}
          >
            {allOk ? 'all ok' : 'degraded'}
          </span>
        </div>
      </div>

      {loading && !data ? (
        <p className="px-4 py-6 font-mono text-[11px] text-slate-600 text-center">Loading…</p>
      ) : (
        <div className="p-3 grid grid-cols-1 sm:grid-cols-3 gap-2">
          {data?.integrations.map((integration) => (
            <IntegrationCard key={integration.name} integration={integration} />
          ))}
        </div>
      )}

      {data?.last_tick_at && (
        <div className="px-4 pb-3">
          <p className="font-mono text-[9px] text-slate-600">
            last tick: {fmtEventTime(data.last_tick_at)}
          </p>
        </div>
      )}
    </div>
  )
}
