import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { DrawdownReport, TimeWindow } from '@/lib/api'

interface Props {
  data: DrawdownReport | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

function fmtDate(ts: string) {
  const d = new Date(ts)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: { timestamp: string; drawdown_pct: number } }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const pt = payload[0].payload
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[10px] text-slate-500 mb-1">{fmtDate(pt.timestamp)}</p>
      <p className="font-mono text-[12px] text-accent-red">
        -{(pt.drawdown_pct * 100).toFixed(2)}%
      </p>
    </div>
  )
}

export function DrawdownChart({ data, loading, window, onWindowChange }: Props) {
  if (loading && !data) {
    return (
      <div className="panel p-5 h-[240px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  const curve = data?.curve ?? []
  const chartData = curve.map((p) => ({
    timestamp: p.timestamp,
    drawdown_pct: p.drawdown_pct,
  }))

  const maxDD = data?.summary.max_drawdown_pct ?? 0
  const minY = Math.min(...chartData.map((p) => p.drawdown_pct), -maxDD) * 1.1

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <span className="panel-header">Drawdown</span>
          {data && (
            <span className="ml-3 font-mono text-[10px] text-accent-red">
              max -{(data.summary.max_drawdown_pct * 100).toFixed(2)}%
            </span>
          )}
        </div>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-red/50 text-accent-red bg-accent-red/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {!chartData.length ? (
        <div className="h-[170px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600">No drawdown data</span>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={170}>
          <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id="ddFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ef4444" stopOpacity={0.15} />
                <stop offset="100%" stopColor="#ef4444" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 4" stroke="#1a2035" vertical={false} />
            <XAxis
              dataKey="timestamp"
              tickFormatter={fmtDate}
              tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
              axisLine={false}
              tickLine={false}
              minTickGap={60}
            />
            <YAxis
              domain={[minY, 0]}
              tickFormatter={(v: number) => `${(v * 100).toFixed(0)}%`}
              tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
              axisLine={false}
              tickLine={false}
              width={44}
            />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone"
              dataKey="drawdown_pct"
              stroke="#ef4444"
              strokeWidth={1.5}
              fill="url(#ddFill)"
              dot={false}
              activeDot={{ r: 3, fill: '#ef4444', stroke: '#06070a', strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}
