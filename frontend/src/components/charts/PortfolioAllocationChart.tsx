import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import type { StrategyAllocation } from '@/lib/api'

interface Props {
  data: StrategyAllocation[]
  loading: boolean
}

const COLORS = ['#00d4a8', '#3b82f6', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899', '#14b8a6']

interface TooltipProps {
  active?: boolean
  payload?: Array<{ payload: StrategyAllocation & { pct: number } }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[11px] text-slate-100">{d.strategy_name}</p>
      <p className="font-mono text-[10px] text-slate-400 mt-0.5">{(d.pct * 100).toFixed(1)}% of equity</p>
      <p className="font-mono text-[10px] text-slate-500">{d.open_trade_count} open trades</p>
    </div>
  )
}

export function PortfolioAllocationChart({ data, loading }: Props) {
  if (loading && !data.length) {
    return (
      <div className="panel p-5 h-[240px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!data.length) {
    return (
      <div className="panel p-5 h-[240px] flex flex-col items-center justify-center gap-2 border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No active allocations</span>
      </div>
    )
  }

  const chartData = data.map((d) => ({
    ...d,
    pct: d.pct_of_equity,
    value: d.pct_of_equity,
  }))

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Capital Allocation</span>
        <span className="font-mono text-[10px] text-slate-600">{data.length} strategies</span>
      </div>
      <div className="flex items-center gap-4">
        <ResponsiveContainer width={140} height={140}>
          <PieChart>
            <Pie
              data={chartData}
              cx="50%"
              cy="50%"
              innerRadius={38}
              outerRadius={62}
              dataKey="value"
              strokeWidth={0}
            >
              {chartData.map((_, i) => (
                <Cell key={i} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip content={<CustomTooltip />} />
          </PieChart>
        </ResponsiveContainer>
        <div className="flex flex-col gap-1.5 flex-1 min-w-0">
          {chartData.map((d, i) => (
            <div key={d.strategy_id} className="flex items-center gap-2">
              <span
                className="w-2 h-2 rounded-full shrink-0"
                style={{ backgroundColor: COLORS[i % COLORS.length] }}
              />
              <span className="font-mono text-[10px] text-slate-400 truncate flex-1">{d.strategy_name}</span>
              <span className="font-mono text-[10px] text-slate-300 shrink-0">
                {(d.pct * 100).toFixed(1)}%
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
