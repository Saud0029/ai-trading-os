interface Props {
  label: string
  value: string
  sub?: string
  trend?: 'up' | 'down' | 'neutral'
  highlight?: boolean
}

const trendColor = {
  up: 'text-accent-green',
  down: 'text-accent-red',
  neutral: 'text-slate-400',
}

export function MetricCard({ label, value, sub, trend = 'neutral', highlight = false }: Props) {
  return (
    <div className={`panel p-4 ${highlight ? 'border-accent-blue/20' : ''}`}>
      <p className="stat-label mb-2">{label}</p>
      <p className={`stat-value ${trendColor[trend]}`}>{value}</p>
      {sub && <p className="font-mono text-[11px] text-slate-600 mt-1">{sub}</p>}
    </div>
  )
}
