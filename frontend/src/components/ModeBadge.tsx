interface Props {
  mode: 'paper' | 'live' | undefined
}

export function ModeBadge({ mode }: Props) {
  if (!mode) return null

  return mode === 'paper' ? (
    <span className="tag bg-accent-blue-dim text-accent-blue border border-accent-blue/20 tracking-widest uppercase">
      PAPER
    </span>
  ) : (
    <span className="tag bg-accent-red-dim text-accent-red border border-accent-red/20 tracking-widest uppercase animate-pulse-slow">
      LIVE
    </span>
  )
}
