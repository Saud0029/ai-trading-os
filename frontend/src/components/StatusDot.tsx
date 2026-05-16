import type { ServiceStatus } from '@/lib/api'

const COLORS: Record<ServiceStatus, string> = {
  ok: 'bg-accent-green shadow-[0_0_8px_rgba(0,212,168,0.6)]',
  degraded: 'bg-accent-amber shadow-[0_0_8px_rgba(245,158,11,0.6)]',
  error: 'bg-accent-red shadow-[0_0_8px_rgba(255,71,87,0.6)]',
  unknown: 'bg-slate-600',
}

interface Props {
  status: ServiceStatus
  size?: 'sm' | 'md'
}

export function StatusDot({ status, size = 'sm' }: Props) {
  const dim = size === 'sm' ? 'w-1.5 h-1.5' : 'w-2 h-2'
  return (
    <span
      className={`inline-block rounded-full flex-shrink-0 ${dim} ${COLORS[status]}`}
      aria-label={status}
    />
  )
}
