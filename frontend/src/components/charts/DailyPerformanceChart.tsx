import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'

import type { DailyPnLPoint } from '@/lib/api'

interface Props {
  data: DailyPnLPoint[] | undefined
  loading?: boolean
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

function fmtDay(d: string) {
  const [, m, day] = d.split('-')
  return `${MONTHS[parseInt(m) - 1]} ${parseInt(day)}`
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: { date: string; pnl: number; trade_count: number } }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const pt = payload[0].payload
  const pnl = pt.pnl
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[10px] text-slate-500 mb-1.5">{fmtDay(pt.date)}</p>
      <p className={`font-mono text-[12px] ${pnl >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
        {pnl >= 0 ? '+' : ''}${Math.abs(pnl).toFixed(2)}
      </p>
      <p className="font-mono text-[10px] text-slate-600 mt-0.5">{pt.trade_count} trades</p>
    </div>
  )
}

export function DailyPerformanceChart({ data, loading }: Props) {
  if (loading && !data) {
    return (
      <div className="panel p-5 h-[200px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!data || data.length === 0) {
    return (
      <div className="panel p-5 h-[200px] flex flex-col items-center justify-center gap-2 border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No daily data yet</span>
        <span className="font-mono text-[10px] text-slate-700">Appears after first trading day</span>
      </div>
    )
  }

  const chartData = data.map((p) => ({
    ...p,
    pnl: parseFloat(p.pnl),
  }))

  const values = chartData.map((p) => p.pnl)
  const absMax = Math.max(...values.map(Math.abs), 1) * 1.15

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Daily Performance</span>
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-sm bg-accent-green/40 border border-accent-green/60" />
            <span className="font-mono text-[9px] text-slate-600">Profit</span>
          </div>
          <div className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-sm bg-accent-red/40 border border-accent-red/60" />
            <span className="font-mono text-[9px] text-slate-600">Loss</span>
          </div>
        </div>
      </div>
      <ResponsiveContainer width="100%" height={140}>
        <BarChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }} barSize={14}>
          <CartesianGrid strokeDasharray="2 4" stroke="#1a2035" vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={fmtDay}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            minTickGap={40}
          />
          <YAxis
            domain={[-absMax, absMax]}
            tickFormatter={(v) => `${v >= 0 ? '+' : ''}$${Math.abs(v).toFixed(0)}`}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <ReferenceLine y={0} stroke="#232d45" strokeWidth={1} />
          <Tooltip content={<CustomTooltip />} cursor={{ fill: '#ffffff08' }} />
          <Bar dataKey="pnl" radius={[2, 2, 0, 0]}>
            {chartData.map((entry, index) => (
              <Cell
                key={`cell-${index}`}
                fill={entry.pnl >= 0 ? '#00d4a820' : '#ff475720'}
                stroke={entry.pnl >= 0 ? '#00d4a8' : '#ff4757'}
                strokeWidth={1}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
