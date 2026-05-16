interface Props {
  score: number
  reasoning?: string
}

function confidenceColor(score: number): string {
  if (score >= 0.75) return 'bg-accent-green'
  if (score >= 0.5) return 'bg-yellow-500'
  return 'bg-red-500'
}

function confidenceLabel(score: number): string {
  if (score >= 0.75) return 'HIGH'
  if (score >= 0.5) return 'MEDIUM'
  return 'LOW'
}

export function AIConfidenceDisplay({ score, reasoning }: Props) {
  const pct = Math.round(score * 100)
  const color = confidenceColor(score)
  const label = confidenceLabel(score)

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between">
        <span className="font-mono text-[11px] text-slate-400 uppercase tracking-wider">
          AI Confidence
        </span>
        <span
          className={`font-mono text-[11px] font-bold ${
            score >= 0.75
              ? 'text-accent-green'
              : score >= 0.5
                ? 'text-yellow-400'
                : 'text-red-400'
          }`}
        >
          {label} · {pct}%
        </span>
      </div>
      <div className="h-1.5 bg-surface-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
      {reasoning && (
        <p className="font-mono text-[10px] text-slate-500 truncate" title={reasoning}>
          {reasoning.slice(0, 90)}
        </p>
      )}
    </div>
  )
}
