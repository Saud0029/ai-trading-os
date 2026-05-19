import { useState, useCallback } from 'react'
import { Sidebar, type NavSection } from '@/components/layout/Sidebar'
import { BacktestConfigForm } from '@/components/backtest/BacktestConfigForm'
import { BacktestRunList } from '@/components/backtest/BacktestRunList'
import { BacktestDetailView } from '@/components/backtest/BacktestDetailView'
import { useBacktestRuns } from '@/hooks/backtest/useBacktestRuns'
import { useBacktestDetail } from '@/hooks/backtest/useBacktestDetail'
import { useBacktestComparison } from '@/hooks/backtest/useBacktestComparison'
import { useHealth } from '@/hooks/useHealth'
import { useWebSocket } from '@/hooks/useWebSocket'

interface BacktestsProps {
  onNavigatePage: (page: 'dashboard' | 'backtests') => void
}

export default function Backtests({ onNavigatePage }: BacktestsProps) {
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [activeTag, setActiveTag] = useState<string | null>(null)
  const [showComparison, setShowComparison] = useState(false)

  const primaryId = selectedIds[0] ?? null
  const secondaryId = selectedIds.length >= 2 ? selectedIds[1] : null

  const { connected } = useWebSocket()
  const { data: health } = useHealth(10_000)
  const { runs, loading: runsLoading } = useBacktestRuns(
    activeTag ? { tags: activeTag } : undefined,
  )
  const { run: primaryRun, trades, loading: detailLoading } = useBacktestDetail(primaryId)
  const { run: secondaryRun } = useBacktestDetail(secondaryId)
  const { comparison } = useBacktestComparison(
    showComparison ? primaryId : null,
    showComparison ? secondaryId : null,
  )

  function handleSelect(id: string, multi: boolean) {
    if (multi) {
      const prev = selectedIds
      if (prev.includes(id)) {
        setSelectedIds(prev.filter((x) => x !== id))
        setShowComparison(false)
      } else if (prev.length >= 2) {
        setSelectedIds([prev[1], id])
      } else {
        setSelectedIds([...prev, id])
      }
    } else {
      setSelectedIds([id])
      setShowComparison(false)
    }
  }

  const handleSidebarNavigate = useCallback(
    (s: NavSection) => {
      if (s !== 'backtests') onNavigatePage('dashboard')
    },
    [onNavigatePage],
  )

  const handleTagFilter = useCallback(
    (tag: string) => setActiveTag((t) => (t === tag ? null : tag)),
    [],
  )

  const handleRunStarted = useCallback(
    (id: string) => {
      setSelectedIds([id])
      setShowComparison(false)
    },
    [],
  )

  const compareToggle = (
    <button
      onClick={() => setShowComparison((v) => !v)}
      className={`font-mono text-[10px] px-2.5 py-1 rounded border ${
        showComparison
          ? 'border-accent-blue text-accent-blue bg-accent-blue/10'
          : 'border-border-subtle text-slate-500 hover:text-slate-300'
      }`}
    >
      {showComparison ? 'Exit Compare' : 'Compare'}
    </button>
  )

  return (
    <div className="flex h-screen bg-surface-950 overflow-hidden">
      <Sidebar
        active="backtests"
        onNavigate={handleSidebarNavigate}
        mode={health?.mode}
        wsConnected={connected}
      />

      {/* Left panel */}
      <div className="w-[380px] flex-shrink-0 flex flex-col h-screen border-r border-border-subtle">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-border-subtle flex-shrink-0">
          <span className="font-mono text-[10px] tracking-widest text-slate-600 uppercase">
            Backtests
          </span>
          {selectedIds.length === 2 && compareToggle}
        </div>

        {/* Config form */}
        <div className="flex-shrink-0 border-b border-border-subtle overflow-y-auto max-h-[45%]">
          <BacktestConfigForm
            onRunStarted={handleRunStarted}
          />
        </div>

        {/* Run list */}
        <div className="flex-1 overflow-y-auto">
          <BacktestRunList
            runs={runs}
            loading={runsLoading}
            selectedIds={selectedIds}
            onSelect={handleSelect}
            onTagFilter={handleTagFilter}
            activeTag={activeTag}
          />
        </div>
      </div>

      {/* Right panel */}
      <div className="flex-1 flex flex-col h-screen min-w-0">
        {/* Header */}
        <div className="flex items-center justify-between px-4 py-3 border-b border-border-subtle flex-shrink-0 bg-surface-950">
          <span className="font-mono text-[11px] text-slate-400">
            {primaryRun
              ? primaryRun.run_name || primaryRun.id.slice(0, 8)
              : 'Select a run'}
          </span>
          {showComparison && secondaryRun && (
            <span className="font-mono text-[10px] text-slate-600">
              vs {secondaryRun.run_name || secondaryRun.id.slice(0, 8)}
            </span>
          )}
        </div>

        {/* Detail / comparison content */}
        <div className="flex-1 overflow-y-auto p-4">
          <BacktestDetailView
            run={primaryRun}
            runB={secondaryRun}
            comparison={comparison}
            showComparison={showComparison && selectedIds.length === 2}
            trades={trades}
            loading={detailLoading}
          />
        </div>
      </div>
    </div>
  )
}
