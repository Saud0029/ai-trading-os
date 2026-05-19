import {
  Activity,
  BrainCircuit,
  Clock,
  Cpu,
  FlaskConical,
  LayoutDashboard,
  Layers,
  Link2,
  type LucideIcon,
  PieChart,
  Server,
  Shield,
  Wifi,
  WifiOff,
} from 'lucide-react'

import { ModeBadge } from '@/components/ModeBadge'

export type NavSection =
  | 'overview'
  | 'positions'
  | 'trades'
  | 'strategies'
  | 'risk'
  | 'portfolio'
  | 'backtests'
  | 'infrastructure'
  | 'ai'
  | 'integrations'

interface NavItem {
  id: NavSection
  label: string
  icon: LucideIcon
  group: string
}

const NAV_ITEMS: NavItem[] = [
  { id: 'overview', label: 'Dashboard', icon: LayoutDashboard, group: 'OVERVIEW' },
  { id: 'positions', label: 'Positions', icon: Layers, group: 'TRADING' },
  { id: 'trades', label: 'Trade History', icon: Clock, group: 'TRADING' },
  { id: 'strategies', label: 'Strategies', icon: Cpu, group: 'TRADING' },
  { id: 'risk', label: 'Risk Monitor', icon: Shield, group: 'RISK' },
  { id: 'portfolio', label: 'Portfolio', icon: PieChart, group: 'ANALYTICS' },
  { id: 'backtests', label: 'Backtests', icon: FlaskConical, group: 'ANALYTICS' },
  { id: 'ai', label: 'AI & Agents', icon: BrainCircuit, group: 'AI' },
  { id: 'integrations', label: 'Integrations', icon: Link2, group: 'SYSTEM' },
  { id: 'infrastructure', label: 'Infrastructure', icon: Server, group: 'SYSTEM' },
]

const GROUPS = ['OVERVIEW', 'TRADING', 'RISK', 'ANALYTICS', 'AI', 'SYSTEM']

interface SidebarProps {
  active: NavSection
  onNavigate: (section: NavSection) => void
  mode?: 'paper' | 'live'
  wsConnected: boolean
}

export function Sidebar({ active, onNavigate, mode, wsConnected }: SidebarProps) {
  return (
    <aside className="w-[220px] flex-shrink-0 flex flex-col h-screen bg-sidebar border-r border-border-subtle">
      {/* Logo */}
      <div className="px-5 pt-5 pb-4 border-b border-border-subtle">
        <div className="flex items-center gap-2.5 mb-3">
          <div className="w-6 h-6 rounded-md bg-accent-green/10 border border-accent-green/30 flex items-center justify-center flex-shrink-0">
            <Activity size={12} className="text-accent-green" />
          </div>
          <span className="font-mono text-[11px] font-bold tracking-[0.15em] text-slate-200 uppercase leading-none">
            AI Trading OS
          </span>
        </div>
        <ModeBadge mode={mode} />
      </div>

      {/* Navigation */}
      <nav className="flex-1 py-3 overflow-y-auto">
        {GROUPS.map((group) => {
          const items = NAV_ITEMS.filter((i) => i.group === group)
          return (
            <div key={group} className="mb-1">
              <span className="section-title">{group}</span>
              {items.map((item) => {
                const Icon = item.icon
                const isActive = active === item.id
                return (
                  <button
                    key={item.id}
                    onClick={() => onNavigate(item.id)}
                    className={`nav-item text-[13px] font-medium ${isActive ? 'nav-item-active' : ''}`}
                  >
                    <Icon
                      size={14}
                      className={isActive ? 'text-accent-blue' : 'text-slate-600'}
                    />
                    {item.label}
                  </button>
                )
              })}
            </div>
          )
        })}
      </nav>

      {/* Bottom status */}
      <div className="px-5 py-4 border-t border-border-subtle space-y-1.5">
        <div className="flex items-center gap-2">
          {wsConnected ? (
            <Wifi size={11} className="text-accent-green" />
          ) : (
            <WifiOff size={11} className="text-slate-600" />
          )}
          <span
            className={`font-mono text-[10px] ${wsConnected ? 'text-accent-green' : 'text-slate-600'}`}
          >
            {wsConnected ? 'Connected' : 'Disconnected'}
          </span>
        </div>
        <span className="font-mono text-[10px] text-slate-700 block">v10.0.0 · Phase 10</span>
      </div>
    </aside>
  )
}
