import type { PerformanceAnalytics, TimeWindow } from '@/lib/api'

interface Props {
  data: PerformanceAnalytics | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

type Highlight = 'green' | 'red' | 'amber' | 'neutral'

function fmtNum(v: number | null | undefined, decimals = 2) {
  if (v == null) return '—'
  return v.toFixed(decimals)
}

function fmtPct(v: number | null | undefined) {
  if (v == null) return '—'
  return (v * 100).toFixed(2) + '%'
}

function fmtExpectancy(v: string | null | undefined) {
  if (!v) return '—'
  const n = parseFloat(v)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function highlight(kind: string, v: number | null | undefined): Highlight {
  if (v == null) return 'neutral'
  if (kind === 'drawdown') return v > 0.1 ? 'red' : 'neutral'
  if (kind === 'ratio') return v >= 1 ? 'green' : v >= 0 ? 'neutral' : 'red'
  if (kind === 'pf') return v >= 1.5 ? 'green' : v >= 1 ? 'neutral' : 'red'
  if (kind === 'pct') return v > 0 ? 'green' : v < 0 ? 'red' : 'neutral'
  if (kind === 'recovery') return v >= 2 ? 'green' : v >= 1 ? 'neutral' : 'red'
  return 'neutral'
}

interface TileProps {
  label: string
  value: string
  sub?: string
  hl?: Highlight
}

function Tile({ label, value, sub, hl = 'neutral' }: TileProps) {
  const valueColor: Record<Highlight, string> = {
    green: 'text-accent-green',
    red: 'text-accent-red',
    amber: 'text-accent-amber',
    neutral: 'text-slate-100',
  }

  return (
    <div className="kpi-card">
      <div className="font-mono text-[9px] text-slate-600 uppercase tracking-widest mb-1">{label}</div>
      <div className={`font-mono text-lg font-semibold ${valueColor[hl]}`}>{value}</div>
      {sub && <div className="font-mono text-[9px] text-slate-600 mt-0.5">{sub}</div>}
    </div>
  )
}

export function AdvancedAnalyticsSection({ data, loading, window, onWindowChange }: Props) {
  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Advanced Analytics</span>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {loading && !data ? (
        <div className="h-[80px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <Tile label="Sharpe" value={fmtNum(data?.sharpe_ratio)} sub="risk-adjusted return" hl={highlight('ratio', data?.sharpe_ratio)} />
          <Tile label="Sortino" value={fmtNum(data?.sortino_ratio)} sub="downside deviation" hl={highlight('ratio', data?.sortino_ratio)} />
          <Tile label="Calmar" value={fmtNum(data?.calmar_ratio)} sub="return / max DD" hl={highlight('ratio', data?.calmar_ratio)} />
          <Tile label="Profit Factor" value={fmtNum(data?.profit_factor)} sub="gross profit / loss" hl={highlight('pf', data?.profit_factor)} />
          <Tile label="Expectancy" value={fmtExpectancy(data?.expectancy)} sub="avg $ per trade" />
          <Tile label="Max Drawdown" value={fmtPct(data?.max_drawdown_pct)} sub="peak to trough" hl={highlight('drawdown', data?.max_drawdown_pct)} />
          <Tile label="Recovery Factor" value={fmtNum(data?.recovery_factor)} sub="net profit / max DD" hl={highlight('recovery', data?.recovery_factor)} />
          <Tile label="CAGR" value={fmtPct(data?.cagr)} sub="compound annual growth" hl={highlight('pct', data?.cagr)} />
        </div>
      )}
    </div>
  )
}
