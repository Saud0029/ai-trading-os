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
  initialBalance: number
  loading?: boolean
}

function fmtDate(ts: string) {
  const d = new Date(ts)
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

function fmtK(v: number) {
  if (Math.abs(v) >= 1000) return `$${(v / 1000).toFixed(1)}k`
  return `$${v.toFixed(0)}`
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: { timestamp: string; equity: number; cumulative_pnl: number } }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const pt = payload[0].payload
  const pnl = pt.cumulative_pnl
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[10px] text-slate-500 mb-1.5">
        {new Date(pt.timestamp).toLocaleString('en-US', {
          month: 'short',
          day: 'numeric',
          hour: '2-digit',
          minute: '2-digit',
        })}
      </p>
      <p className="font-mono text-[12px] text-slate-100">
        ${pt.equity.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
      </p>
      <p className={`font-mono text-[11px] mt-0.5 ${pnl >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
        {pnl >= 0 ? '+' : ''}${pnl.toFixed(2)}
      </p>
    </div>
  )
}

export function EquityCurveChart({ data, initialBalance, loading }: Props) {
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
        <span className="font-mono text-[11px] text-slate-600">No equity data yet</span>
        <span className="font-mono text-[10px] text-slate-700">Data appears after first trade closes</span>
      </div>
    )
  }

  const chartData = data.map((p) => ({
    timestamp: p.timestamp,
    equity: parseFloat(p.equity),
    cumulative_pnl: parseFloat(p.cumulative_pnl),
  }))

  const equities = chartData.map((p) => p.equity)
  const minEq = Math.min(...equities, initialBalance) * 0.997
  const maxEq = Math.max(...equities, initialBalance) * 1.003

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Equity Curve</span>
        <span className="font-mono text-[10px] text-slate-600">30d</span>
      </div>
      <ResponsiveContainer width="100%" height={210}>
        <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="equityFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#00d4a8" stopOpacity={0.12} />
              <stop offset="100%" stopColor="#00d4a8" stopOpacity={0} />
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
            domain={[minEq, maxEq]}
            tickFormatter={fmtK}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <ReferenceLine
            y={initialBalance}
            stroke="#232d45"
            strokeDasharray="4 4"
            strokeWidth={1}
          />
          <Tooltip content={<CustomTooltip />} />
          <Area
            type="monotone"
            dataKey="equity"
            stroke="#00d4a8"
            strokeWidth={1.5}
            fill="url(#equityFill)"
            dot={false}
            activeDot={{ r: 3, fill: '#00d4a8', stroke: '#06070a', strokeWidth: 2 }}
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
