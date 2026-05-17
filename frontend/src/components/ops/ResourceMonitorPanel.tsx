import { Cpu } from 'lucide-react'
import { useSystemMetrics } from '@/hooks/useSystemMetrics'

function BarGauge({
  label,
  value,
  subLabel,
}: {
  label: string
  value: number
  subLabel: string
}) {
  const color =
    value >= 90 ? 'bg-red-500' : value >= 75 ? 'bg-yellow-400' : 'bg-accent-green'

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <span className="text-slate-400 text-[11px] font-mono uppercase tracking-wider">
          {label}
        </span>
        <span
          className={`text-xs font-mono font-bold ${
            value >= 90 ? 'text-red-400' : value >= 75 ? 'text-yellow-400' : 'text-accent-green'
          }`}
        >
          {value.toFixed(1)}%
        </span>
      </div>
      <div className="w-full bg-surface-800 rounded-full h-2 overflow-hidden">
        <div
          className={`${color} h-2 rounded-full transition-all duration-500`}
          style={{ width: `${Math.min(value, 100)}%` }}
        />
      </div>
      <div className="text-slate-600 text-[10px] font-mono">{subLabel}</div>
    </div>
  )
}

export function ResourceMonitorPanel() {
  const { data, loading } = useSystemMetrics(10_000)

  return (
    <div className="bg-panel border border-border-subtle rounded-xl p-4 space-y-4">
      <div className="flex items-center gap-2">
        <Cpu size={14} className="text-accent-blue" />
        <span className="font-mono text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          Resource Monitor
        </span>
      </div>

      {loading && !data ? (
        <div className="text-slate-600 text-xs font-mono">Loading…</div>
      ) : data ? (
        <div className="space-y-4">
          <BarGauge
            label="CPU"
            value={data.cpu_percent}
            subLabel="Processor load"
          />
          <BarGauge
            label="Memory"
            value={data.memory_percent}
            subLabel={`${data.memory_used_mb.toFixed(0)} MB / ${data.memory_total_mb.toFixed(0)} MB`}
          />
          <BarGauge
            label="Disk"
            value={data.disk_percent}
            subLabel={`${data.disk_used_gb.toFixed(1)} GB / ${data.disk_total_gb.toFixed(1)} GB`}
          />
        </div>
      ) : (
        <div className="text-slate-600 text-xs font-mono">No data</div>
      )}
    </div>
  )
}
