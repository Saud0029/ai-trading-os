import {
  Area,
  AreaChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { BacktestEquityPoint } from '@/lib/api'

interface Props {
  data: BacktestEquityPoint[]
  dataB?: BacktestEquityPoint[]
  nameA?: string
  nameB?: string
}

function fmtDate(ts: string) {
  return new Date(ts).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
}

export function BacktestDrawdownChart({ data, dataB, nameA = 'Run A', nameB = 'Run B' }: Props) {
  if (!data?.length) {
    return (
      <div className="panel p-4 h-[180px] flex items-center justify-center border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No drawdown data</span>
      </div>
    )
  }

  const isComparison = !!dataB?.length

  const chartData = data.map((pt, i) => ({
    ts: pt.ts,
    ddA: -pt.drawdown_pct,
    ddB: dataB?.[i] != null ? -dataB[i].drawdown_pct : null,
  }))

  return (
    <div className="panel p-4">
      <div className="flex items-center justify-between mb-3">
        <span className="panel-header">Drawdown</span>
      </div>
      <ResponsiveContainer width="100%" height={150}>
        <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="ddFillA" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#ff4d6a" stopOpacity={0.15} />
              <stop offset="100%" stopColor="#ff4d6a" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="ddFillB" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#4d9ef1" stopOpacity={0.15} />
              <stop offset="100%" stopColor="#4d9ef1" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="2 4" stroke="#1a2035" vertical={false} />
          <XAxis
            dataKey="ts"
            tickFormatter={fmtDate}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            minTickGap={60}
          />
          <YAxis
            tickFormatter={(v) => `${v.toFixed(0)}%`}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={40}
          />
          <Tooltip
            contentStyle={{ background: '#0d1117', border: '1px solid #1a2035', borderRadius: 4 }}
            labelStyle={{ color: '#64748b', fontFamily: 'JetBrains Mono', fontSize: 10 }}
            itemStyle={{ color: '#94a3b8', fontFamily: 'JetBrains Mono', fontSize: 11 }}
          />
          {isComparison && (
            <Legend wrapperStyle={{ fontFamily: 'JetBrains Mono', fontSize: 10 }} />
          )}
          <Area
            type="monotone"
            dataKey="ddA"
            name={isComparison ? nameA : 'Drawdown'}
            stroke="#ff4d6a"
            strokeWidth={1.5}
            fill="url(#ddFillA)"
            dot={false}
          />
          {isComparison && (
            <Area
              type="monotone"
              dataKey="ddB"
              name={nameB}
              stroke="#4d9ef1"
              strokeWidth={1.5}
              fill="url(#ddFillB)"
              dot={false}
            />
          )}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
