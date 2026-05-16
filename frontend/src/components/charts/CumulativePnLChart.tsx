import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import type { EquityPoint } from '@/lib/api'

interface Props {
  data: EquityPoint[] | undefined
  loading?: boolean
}

function fmtDate(ts: string) {
  const d = new Date(ts)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: { timestamp: string; cumulative_pnl: number } }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const pt = payload[0].payload
  const pnl = pt.cumulative_pnl
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[10px] text-slate-500 mb-1.5">
        {new Date(pt.timestamp).toLocaleDateString('en-US', {
          month: 'short',
          day: 'numeric',
        })}
      </p>
      <p className={`font-mono text-[12px] ${pnl >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
        {pnl >= 0 ? '+' : ''}$
        {Math.abs(pnl).toLocaleString('en-US', {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        })}
      </p>
    </div>
  )
}

export function CumulativePnLChart({ data, loading }: Props) {
  if (loading && !data) {
    return (
      <div className="panel p-5 h-[280px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="panel p-5 h-[280px] flex flex-col items-center justify-center gap-2 border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No P&L history yet</span>
        <span className="font-mono text-[10px] text-slate-700">Builds after first closed trade</span>
      </div>
    )
  }

  const chartData = data.map((p) => ({
    timestamp: p.timestamp,
    cumulative_pnl: parseFloat(p.cumulative_pnl),
  }))

  const lastPnL = chartData[chartData.length - 1]?.cumulative_pnl ?? 0
  const positive = lastPnL >= 0
  const strokeColor = positive ? '#00d4a8' : '#ff4757'
  const gradId = positive ? 'pnlFillPos' : 'pnlFillNeg'

  const values = chartData.map((p) => p.cumulative_pnl)
  const minVal = Math.min(...values, 0) * 1.05
  const maxVal = Math.max(...values, 0) * 1.05

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Cumulative P&amp;L</span>
        <span
          className={`font-mono text-[11px] font-semibold ${positive ? 'text-accent-green' : 'text-accent-red'}`}
        >
          {lastPnL >= 0 ? '+' : ''}${lastPnL.toFixed(2)}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={210}>
        <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor={strokeColor} stopOpacity={0.14} />
              <stop offset="100%" stopColor={strokeColor} stopOpacity={0} />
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
            domain={[minVal, maxVal]}
            tickFormatter={(v) => `${v >= 0 ? '+' : ''}$${Math.abs(v).toFixed(0)}`}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={56}
          />
          <ReferenceLine y={0} stroke="#ff475740" strokeWidth={1} strokeDasharray="4 4" />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="cumulative_pnl"
            stroke={strokeColor}
            strokeWidth={1.5}
            fill={`url(#${gradId})`}
            dot={false}
            activeDot={{ r: 3, fill: strokeColor, stroke: '#06070a', strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
