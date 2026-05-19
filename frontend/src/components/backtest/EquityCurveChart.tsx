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
  initialCapital?: number
  nameA?: string
  nameB?: string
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

export function BacktestEquityCurveChart({
  data,
  dataB,
  initialCapital,
  nameA = 'Run A',
  nameB = 'Run B',
  loading,
}: Props) {
  if (loading && !data?.length) {
    return (
      <div className="panel p-4 h-[260px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!data?.length) {
    return (
      <div className="panel p-4 h-[260px] flex items-center justify-center border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No equity data</span>
      </div>
    )
  }

  const isComparison = !!dataB?.length

  const chartData = data.map((pt, i) => ({
    ts: pt.ts,
    equityA: pt.equity,
    equityB: dataB?.[i]?.equity ?? null,
  }))

  const allEquities = [
    ...data.map((p) => p.equity),
    ...(dataB?.map((p) => p.equity) ?? []),
    initialCapital ?? 0,
  ].filter(Boolean)
  const minEq = Math.min(...allEquities) * 0.997
  const maxEq = Math.max(...allEquities) * 1.003

  return (
    <div className="panel p-4">
      <div className="flex items-center justify-between mb-3">
        <span className="panel-header">Equity Curve</span>
        {isComparison && (
          <span className="font-mono text-[10px] text-slate-600">Comparison</span>
        )}
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
          <defs>
            <linearGradient id="btFillA" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#00d4a8" stopOpacity={0.12} />
              <stop offset="100%" stopColor="#00d4a8" stopOpacity={0} />
            </linearGradient>
            <linearGradient id="btFillB" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#4d9ef1" stopOpacity={0.12} />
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
            domain={[minEq, maxEq]}
            tickFormatter={fmtK}
            tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
            axisLine={false}
            tickLine={false}
            width={52}
          />
          <Tooltip
            contentStyle={{ background: '#0d1117', border: '1px solid #1a2035', borderRadius: 4 }}
            labelStyle={{ color: '#64748b', fontFamily: 'JetBrains Mono', fontSize: 10 }}
            itemStyle={{ color: '#94a3b8', fontFamily: 'JetBrains Mono', fontSize: 11 }}
            labelFormatter={(v) => new Date(v).toLocaleDateString()}
          />
          {isComparison && (
            <Legend wrapperStyle={{ fontFamily: 'JetBrains Mono', fontSize: 10 }} />
          )}
          <Area
            type="monotone"
            dataKey="equityA"
            name={isComparison ? nameA : 'Equity'}
            stroke="#00d4a8"
            strokeWidth={1.5}
            fill="url(#btFillA)"
            dot={false}
            activeDot={{ r: 3, fill: '#00d4a8' }}
          />
          {isComparison && (
            <Area
              type="monotone"
              dataKey="equityB"
              name={nameB}
              stroke="#4d9ef1"
              strokeWidth={1.5}
              fill="url(#btFillB)"
              dot={false}
              activeDot={{ r: 3, fill: '#4d9ef1' }}
            />
          )}
        </AreaChart>
      </ResponsiveContainer>
    </div>
  )
}
