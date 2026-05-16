import { TopBar } from '@/components/TopBar'
import { SystemStatusPanel } from '@/components/SystemStatusPanel'
import { MetricCard } from '@/components/MetricCard'
import { ActivityFeed } from '@/components/ActivityFeed'
import { useHealth } from '@/hooks/useHealth'
import { useWebSocket } from '@/hooks/useWebSocket'

export default function Dashboard() {
  const { data: health, loading, error } = useHealth(10_000)
  const { connected } = useWebSocket()

  return (
    <div className="min-h-screen bg-surface-950 flex flex-col">
      <TopBar
        mode={health?.mode}
        systemStatus={health?.status ?? 'unknown'}
        wsConnected={connected}
      />

      <main className="flex-1 p-6 grid grid-cols-12 gap-4 max-w-[1600px] mx-auto w-full">

        {/* KPI row */}
        <div className="col-span-12 grid grid-cols-2 sm:grid-cols-4 gap-4">
          <MetricCard
            label="Total P&L"
            value="—"
            sub="paper mode"
            trend="neutral"
          />
          <MetricCard
            label="Open Positions"
            value="0"
            sub="no active trades"
            trend="neutral"
          />
          <MetricCard
            label="Strategies Active"
            value="0"
            sub="none configured"
            trend="neutral"
          />
          <MetricCard
            label="Risk Score"
            value="—"
            sub="engine idle"
            trend="neutral"
          />
        </div>

        {/* Left column */}
        <div className="col-span-12 lg:col-span-4 space-y-4">
          <SystemStatusPanel health={health} loading={loading} error={error} />

          {/* Strategy status placeholder */}
          <div className="panel p-5">
            <span className="panel-header block mb-4">Strategies</span>
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <div className="w-10 h-10 rounded-full bg-surface-700 border border-border-subtle flex items-center justify-center mb-3">
                <span className="font-mono text-slate-600 text-lg">∅</span>
              </div>
              <p className="font-mono text-xs text-slate-600">No strategies configured</p>
              <p className="font-mono text-[10px] text-slate-700 mt-1">Phase 2</p>
            </div>
          </div>
        </div>

        {/* Center / chart area */}
        <div className="col-span-12 lg:col-span-5 space-y-4">
          {/* Price chart placeholder */}
          <div className="panel p-5 h-72 flex flex-col">
            <span className="panel-header block mb-4">Price Chart</span>
            <div className="flex-1 flex items-center justify-center">
              <div className="text-center">
                <div className="font-mono text-4xl text-border-subtle mb-2">∿</div>
                <p className="font-mono text-xs text-slate-700">Market data — Phase 2</p>
              </div>
            </div>
          </div>

          {/* AI analysis placeholder */}
          <div className="panel p-5">
            <span className="panel-header block mb-4">AI Analysis</span>
            <div className="flex items-start gap-3 py-2">
              <div className="w-5 h-5 rounded bg-accent-purple/10 border border-accent-purple/20 flex items-center justify-center flex-shrink-0 mt-0.5">
                <span className="text-accent-purple text-[10px] font-bold">AI</span>
              </div>
              <p className="font-mono text-xs text-slate-600 leading-relaxed">
                AI analysis engine will surface here once strategies are connected.
                <span className="block mt-1 text-slate-700">Phase 3</span>
              </p>
            </div>
          </div>
        </div>

        {/* Right column — activity log */}
        <div className="col-span-12 lg:col-span-3">
          <div className="h-[calc(72px*2+16px+340px)]">
            <ActivityFeed />
          </div>
        </div>

      </main>

      {/* Footer bar */}
      <footer className="h-7 flex items-center px-6 border-t border-border-subtle">
        <span className="font-mono text-[10px] text-slate-700">
          AI Trading OS · Phase 1 · Paper Mode · {new Date().getFullYear()}
        </span>
      </footer>
    </div>
  )
}
