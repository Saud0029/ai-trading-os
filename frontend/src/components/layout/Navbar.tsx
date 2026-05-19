import { useEffect, useState } from 'react'

import { ModeBadge } from '@/components/ModeBadge'
import { StatusDot } from '@/components/StatusDot'
import type { ServiceStatus } from '@/lib/api'

import type { NavSection } from './Sidebar'

const SECTION_LABELS: Record<NavSection, string> = {
  overview: 'Dashboard Overview',
  positions: 'Open Positions',
  trades: 'Trade History',
  strategies: 'Strategy Management',
  risk: 'Risk Monitor',
  portfolio: 'Portfolio Analytics',
  backtests: 'Backtests',
  ai: 'AI & Agents',
  integrations: 'Integrations',
  infrastructure: 'System Infrastructure',
}

interface NavbarProps {
  section: NavSection
  mode?: 'paper' | 'live'
  wsConnected: boolean
  systemStatus?: ServiceStatus
}

export function Navbar({ section, mode, wsConnected, systemStatus }: NavbarProps) {
  const [time, setTime] = useState(() => new Date())

  useEffect(() => {
    const id = setInterval(() => setTime(new Date()), 1000)
    return () => clearInterval(id)
  }, [])

  const utcTime = time.toISOString().replace('T', ' ').slice(0, 19)

  return (
    <header className="h-12 flex items-center justify-between px-6 border-b border-border-subtle bg-surface-900/60 backdrop-blur-sm flex-shrink-0">
      <h1 className="font-mono text-[13px] font-semibold text-slate-200 tracking-wide">
        {SECTION_LABELS[section]}
      </h1>

      <div className="flex items-center gap-5">
        <span className="font-mono text-[11px] text-slate-600 tabular-nums">{utcTime} UTC</span>

        <div className="flex items-center gap-1.5">
          <StatusDot status={wsConnected ? 'ok' : 'error'} size="sm" />
          <span className="font-mono text-[11px] text-slate-500">WS</span>
        </div>

        <div className="flex items-center gap-1.5">
          <StatusDot status={systemStatus ?? 'unknown'} size="sm" />
          <span className="font-mono text-[11px] text-slate-500">API</span>
        </div>

        <ModeBadge mode={mode} />
      </div>
    </header>
  )
}
