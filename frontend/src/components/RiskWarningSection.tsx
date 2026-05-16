import { RiskSnapshot } from '@/lib/api'

interface Props {
  data: RiskSnapshot | null
}

export function RiskWarningSection({ data }: Props) {
  const alerts = data?.alerts ?? []
  const warnings = data?.warnings ?? []

  if (alerts.length === 0 && warnings.length === 0) return null

  return (
    <div className="space-y-2">
      {alerts.map((msg, i) => (
        <div
          key={i}
          className="flex items-start gap-2 bg-red-400/10 border border-red-400/30 rounded px-3 py-2"
        >
          <span className="text-red-400 mt-0.5 text-xs">▲</span>
          <span className="font-mono text-xs text-red-300">{msg}</span>
        </div>
      ))}
      {warnings.map((msg, i) => (
        <div
          key={i}
          className="flex items-start gap-2 bg-yellow-400/10 border border-yellow-400/30 rounded px-3 py-2"
        >
          <span className="text-yellow-400 mt-0.5 text-xs">!</span>
          <span className="font-mono text-xs text-yellow-300">{msg}</span>
        </div>
      ))}
    </div>
  )
}
