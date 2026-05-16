import type { LucideIcon } from 'lucide-react'
import { TrendingDown, TrendingUp } from 'lucide-react'

interface KPICardProps {
  label: string
  value: string | number
  sub?: string
  trend?: 'up' | 'down' | 'neutral'
  icon?: LucideIcon
  progressPct?: number
  highlight?: boolean
}

const trendColor = {
  up: 'text-accent-green',
  down: 'text-accent-red',
  neutral: 'text-slate-100',
}

const borderColor = {
  up: 'border-t-accent-green/60',
  down: 'border-t-accent-red/60',
  neutral: 'border-t-border-DEFAULT',
}

export function KPICard({
  label,
  value,
  sub,
  trend = 'neutral',
  icon: Icon,
  progressPct,
  highlight = false,
}: KPICardProps) {
  return (
    <div
      className={`kpi-card ${borderColor[trend]} ${highlight ? 'bg-surface-700' : ''} animate-slide-up`}
    >
      <div className="flex items-start justify-between">
        <span className="panel-header">{label}</span>
        <div className="flex items-center gap-1.5">
          {trend === 'up' && <TrendingUp size={11} className="text-accent-green/60" />}
          {trend === 'down' && <TrendingDown size={11} className="text-accent-red/60" />}
          {Icon && <Icon size={13} className="text-slate-600" />}
        </div>
      </div>

      <div className={`font-mono text-xl font-semibold leading-tight ${trendColor[trend]}`}>
        {value}
      </div>

      {sub && <div className="font-mono text-[10px] text-slate-600 leading-tight">{sub}</div>}

      {progressPct !== undefined && (
        <div className="mt-2">
          <div className="h-[2px] bg-surface-600 rounded-full overflow-hidden">
            <div
              className={`h-full rounded-full transition-all duration-500 ${
                progressPct >= 100
                  ? 'bg-accent-green'
                  : progressPct >= 80
                    ? 'bg-accent-amber'
                    : 'bg-accent-blue'
              }`}
              style={{ width: `${Math.min(progressPct, 100)}%` }}
            />
          </div>
          <div className="flex justify-between mt-1">
            <span className="font-mono text-[9px] text-slate-700">0%</span>
            <span className="font-mono text-[9px] text-slate-700">100%</span>
          </div>
        </div>
      )}
    </div>
  )
}
