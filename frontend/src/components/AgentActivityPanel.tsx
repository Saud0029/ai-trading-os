import { Activity, AlertTriangle, CheckCircle, Loader, XCircle } from 'lucide-react'
import { useAgentStatus } from '@/hooks/useAgentStatus'
import { AgentState, AgentStatus } from '@/lib/api'

function StateIcon({ state }: { state: AgentState }) {
  if (state === 'running') return <CheckCircle size={12} className="text-accent-green" />
  if (state === 'starting') return <Loader size={12} className="text-accent-blue animate-spin" />
  if (state === 'degraded') return <AlertTriangle size={12} className="text-yellow-400" />
  return <XCircle size={12} className="text-red-400" />
}

function stateColor(state: AgentState, ageSeconds: number): string {
  if (state === 'stopped') return 'border-surface-700'
  if (state === 'degraded' || ageSeconds > 45) return 'border-yellow-500/40'
  if (state === 'running') return 'border-accent-green/20'
  return 'border-accent-blue/20'
}

function AgentCard({ agent }: { agent: AgentStatus }) {
  const stale = agent.heartbeat_age_seconds > 45
  const border = stateColor(agent.state, agent.heartbeat_age_seconds)

  return (
    <div className={`rounded-lg border ${border} bg-surface-900 p-3 space-y-2`}>
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1.5">
          <StateIcon state={stale ? 'degraded' : agent.state} />
          <span className="font-mono text-[12px] font-semibold text-slate-200 capitalize">
            {agent.agent_name.replace('_', ' ')}
          </span>
        </div>
        <span
          className={`font-mono text-[10px] uppercase px-1.5 py-0.5 rounded ${
            stale || agent.state === 'degraded'
              ? 'bg-yellow-500/10 text-yellow-400'
              : agent.state === 'running'
                ? 'bg-accent-green/10 text-accent-green'
                : agent.state === 'stopped'
                  ? 'bg-surface-800 text-slate-600'
                  : 'bg-accent-blue/10 text-accent-blue'
          }`}
        >
          {stale ? 'stale' : agent.state}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-x-3 gap-y-0.5">
        <span className="font-mono text-[10px] text-slate-500">heartbeat</span>
        <span className={`font-mono text-[10px] ${stale ? 'text-yellow-400' : 'text-slate-400'}`}>
          {agent.heartbeat_age_seconds < 60
            ? `${agent.heartbeat_age_seconds.toFixed(0)}s ago`
            : `${(agent.heartbeat_age_seconds / 60).toFixed(1)}m ago`}
        </span>

        <span className="font-mono text-[10px] text-slate-500">events</span>
        <span className="font-mono text-[10px] text-slate-400">{agent.events_processed}</span>

        <span className="font-mono text-[10px] text-slate-500">errors</span>
        <span className={`font-mono text-[10px] ${agent.errors > 0 ? 'text-red-400' : 'text-slate-400'}`}>
          {agent.errors}
        </span>

        {agent.restart_count > 0 && (
          <>
            <span className="font-mono text-[10px] text-slate-500">restarts</span>
            <span className="font-mono text-[10px] text-yellow-400">{agent.restart_count}</span>
          </>
        )}
      </div>

      {agent.last_event_type && (
        <p className="font-mono text-[9px] text-slate-600 truncate">
          last: {agent.last_event_type}
        </p>
      )}
    </div>
  )
}

export function AgentActivityPanel() {
  const { agents, watchdogHealthy, loading } = useAgentStatus()

  return (
    <div className="panel">
      <div className="panel-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity size={14} className="text-accent-blue" />
          <span className="panel-title">Agent Activity</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span className="font-mono text-[10px] text-slate-500">watchdog</span>
          <span
            className={`font-mono text-[10px] ${watchdogHealthy ? 'text-accent-green' : 'text-yellow-400'}`}
          >
            {watchdogHealthy ? 'healthy' : 'warning'}
          </span>
        </div>
      </div>

      {loading && agents.length === 0 ? (
        <p className="px-4 py-6 font-mono text-[11px] text-slate-600 text-center">Loading…</p>
      ) : (
        <div className="p-3 grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-2">
          {agents.map((a) => (
            <AgentCard key={a.agent_name} agent={a} />
          ))}
        </div>
      )}
    </div>
  )
}
