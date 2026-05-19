import { useState, useEffect } from 'react'
import { ChevronDown, ChevronRight, Save, Play, Trash2 } from 'lucide-react'
import { BacktestConfig, BacktestRunType } from '@/lib/api'
import { useOHLCVStatus } from '@/hooks/backtest/useOHLCVStatus'
import { useRunBacktest } from '@/hooks/backtest/useRunBacktest'

const STRATEGIES = ['rsi', 'ema_crossover', 'macd', 'breakout', 'vwap', 'momentum']
const TIMEFRAMES = ['1m', '5m', '15m', '1h', '4h', '1d']
const RUN_TYPES: { value: BacktestRunType; label: string }[] = [
  { value: 'single', label: 'Single Strategy' },
  { value: 'portfolio', label: 'Portfolio' },
  { value: 'sweep', label: 'Parameter Sweep' },
  { value: 'walk_forward', label: 'Walk-Forward' },
]

const DEFAULT_CONFIG: Partial<BacktestConfig> = {
  symbol: 'BTCUSDT',
  timeframe: '1h',
  strategy: 'rsi',
  initial_capital: 10000,
  commission_percent: 0.1,
  slippage_bps: 5.0,
  spread_bps: 2.0,
  warmup_bars: 50,
  random_seed: 42,
  ai_enabled: false,
}

interface Props {
  onRunStarted: (runId: string) => void
}

function CoverageBar({ symbol, timeframe, start, end }: {
  symbol: string; timeframe: string; start: string; end: string
}) {
  const { status, loading } = useOHLCVStatus(symbol, timeframe, start, end)
  if (!symbol || !start || !end) return null
  if (loading) return <div className="text-[10px] font-mono text-slate-600 mt-1">Checking coverage…</div>
  if (!status) return null
  const color = status.has_full_coverage
    ? 'text-accent-green'
    : status.coverage_pct > 50
    ? 'text-amber-400'
    : 'text-accent-red'
  return (
    <div className={`text-[10px] font-mono mt-1 ${color}`}>
      Coverage: {status.coverage_pct.toFixed(1)}% · {status.total_bars} bars
      {!status.has_full_coverage && ` · ${status.gaps.length} gap(s)`}
    </div>
  )
}

export function BacktestConfigForm({ onRunStarted }: Props) {
  const [runType, setRunType] = useState<BacktestRunType>('single')
  const [config, setConfig] = useState<Partial<BacktestConfig>>(DEFAULT_CONFIG)
  const [startDate, setStartDate] = useState('2024-01-01')
  const [endDate, setEndDate] = useState('2024-03-01')
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [presetName, setPresetName] = useState('')
  const [savedPresets, setSavedPresets] = useState<string[]>([])

  const { submit, status: runStatus, error: runError, runId } = useRunBacktest()

  // Load preset names from localStorage
  useEffect(() => {
    const keys = Object.keys(localStorage).filter((k) => k.startsWith('bt_preset_'))
    setSavedPresets(keys.map((k) => k.replace('bt_preset_', '')))
  }, [])

  useEffect(() => {
    if (runId && runStatus === 'running') {
      onRunStarted(runId)
    }
  }, [runId, runStatus, onRunStarted])

  const handleSubmit = async () => {
    const fullConfig: BacktestConfig = {
      symbol: config.symbol || 'BTCUSDT',
      timeframe: config.timeframe || '1h',
      start_date: `${startDate}T00:00:00Z`,
      end_date: `${endDate}T00:00:00Z`,
      ...config,
      ...(runType === 'portfolio' && { strategy: undefined }),
    }
    await submit(fullConfig)
  }

  const savePreset = () => {
    if (!presetName) return
    localStorage.setItem(`bt_preset_${presetName}`, JSON.stringify({ config, runType, startDate, endDate }))
    setSavedPresets((p) => [...new Set([...p, presetName])])
    setPresetName('')
  }

  const loadPreset = (name: string) => {
    const raw = localStorage.getItem(`bt_preset_${name}`)
    if (!raw) return
    try {
      const { config: c, runType: rt, startDate: sd, endDate: ed } = JSON.parse(raw) as {
        config: Partial<BacktestConfig>
        runType: BacktestRunType
        startDate: string
        endDate: string
      }
      setConfig(c)
      setRunType(rt)
      setStartDate(sd)
      setEndDate(ed)
    } catch { /* ignore */ }
  }

  const deletePreset = (name: string) => {
    localStorage.removeItem(`bt_preset_${name}`)
    setSavedPresets((p) => p.filter((n) => n !== name))
  }

  const field = (label: string, children: React.ReactNode) => (
    <div className="flex flex-col gap-0.5">
      <label className="font-mono text-[10px] text-slate-500 uppercase tracking-wider">{label}</label>
      {children}
    </div>
  )

  const input = (
    value: string | number | undefined,
    onChange: (v: string) => void,
    type = 'text',
  ) => (
    <input
      type={type}
      value={value ?? ''}
      onChange={(e) => onChange(e.target.value)}
      className="bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[12px] px-2 py-1.5 w-full focus:outline-none focus:border-accent-blue/50"
    />
  )

  const isRunning = runStatus === 'running' || runStatus === 'pending'

  return (
    <div className="panel p-4 space-y-4">
      <div className="flex items-center justify-between">
        <span className="panel-header">New Backtest</span>
        {runError && <span className="text-[10px] font-mono text-accent-red">{runError}</span>}
      </div>

      {/* Presets */}
      {savedPresets.length > 0 && (
        <div className="flex flex-wrap gap-1.5">
          {savedPresets.map((name) => (
            <div key={name} className="flex items-center gap-1 bg-surface border border-border-subtle rounded px-2 py-0.5">
              <button onClick={() => loadPreset(name)} className="font-mono text-[10px] text-slate-300 hover:text-slate-100">{name}</button>
              <button onClick={() => deletePreset(name)} className="text-slate-600 hover:text-accent-red">
                <Trash2 size={9} />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Run type */}
      {field('Run Type',
        <div className="flex gap-1.5 flex-wrap">
          {RUN_TYPES.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => setRunType(value)}
              className={`px-2 py-1 rounded text-[10px] font-mono border ${
                runType === value
                  ? 'border-accent-blue text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-500 hover:text-slate-300'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Basic fields */}
      <div className="grid grid-cols-2 gap-3">
        {field('Symbol', input(config.symbol, (v) => setConfig((c) => ({ ...c, symbol: v }))))}
        {field('Timeframe',
          <select
            value={config.timeframe}
            onChange={(e) => setConfig((c) => ({ ...c, timeframe: e.target.value }))}
            className="bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[12px] px-2 py-1.5 w-full focus:outline-none"
          >
            {TIMEFRAMES.map((tf) => <option key={tf} value={tf}>{tf}</option>)}
          </select>
        )}
        {field('Start Date',
          <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)}
            className="bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[12px] px-2 py-1.5 w-full focus:outline-none" />
        )}
        {field('End Date',
          <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)}
            className="bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[12px] px-2 py-1.5 w-full focus:outline-none" />
        )}
        {runType === 'single' && field('Strategy',
          <select
            value={config.strategy}
            onChange={(e) => setConfig((c) => ({ ...c, strategy: e.target.value }))}
            className="bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[12px] px-2 py-1.5 w-full focus:outline-none"
          >
            {STRATEGIES.map((s) => <option key={s} value={s}>{s.replace('_', ' ')}</option>)}
          </select>
        )}
        {field('Capital ($)', input(config.initial_capital, (v) => setConfig((c) => ({ ...c, initial_capital: parseFloat(v) || 10000 })), 'number'))}
      </div>

      {/* OHLCV coverage */}
      <CoverageBar
        symbol={config.symbol || ''}
        timeframe={config.timeframe || '1h'}
        start={`${startDate}T00:00:00`}
        end={`${endDate}T00:00:00`}
      />

      {/* Advanced section */}
      <button
        onClick={() => setShowAdvanced((v) => !v)}
        className="flex items-center gap-1 text-[10px] font-mono text-slate-500 hover:text-slate-300"
      >
        {showAdvanced ? <ChevronDown size={11} /> : <ChevronRight size={11} />}
        Advanced Options
      </button>

      {showAdvanced && (
        <div className="grid grid-cols-2 gap-3">
          {field('Commission %', input(config.commission_percent, (v) => setConfig((c) => ({ ...c, commission_percent: parseFloat(v) || 0 })), 'number'))}
          {field('Slippage bps', input(config.slippage_bps, (v) => setConfig((c) => ({ ...c, slippage_bps: parseFloat(v) || 0 })), 'number'))}
          {field('Warmup Bars', input(config.warmup_bars, (v) => setConfig((c) => ({ ...c, warmup_bars: parseInt(v) || 50 })), 'number'))}
          {field('Random Seed', input(config.random_seed, (v) => setConfig((c) => ({ ...c, random_seed: parseInt(v) || 42 })), 'number'))}
          <div className="flex items-center gap-2 col-span-2">
            <input type="checkbox" id="ai_enabled" checked={!!config.ai_enabled}
              onChange={(e) => setConfig((c) => ({ ...c, ai_enabled: e.target.checked }))}
              className="accent-accent-blue" />
            <label htmlFor="ai_enabled" className="font-mono text-[11px] text-slate-400">Enable AI Analysis</label>
          </div>
        </div>
      )}

      {/* Save preset */}
      <div className="flex gap-2">
        <input
          placeholder="Preset name…"
          value={presetName}
          onChange={(e) => setPresetName(e.target.value)}
          className="flex-1 bg-surface border border-border-subtle rounded text-slate-200 font-mono text-[11px] px-2 py-1.5 focus:outline-none"
        />
        <button
          onClick={savePreset}
          disabled={!presetName}
          className="flex items-center gap-1 px-2 py-1.5 rounded border border-border-subtle text-slate-400 hover:text-slate-200 font-mono text-[10px] disabled:opacity-30"
        >
          <Save size={10} /> Save
        </button>
      </div>

      {/* Submit */}
      <button
        onClick={handleSubmit}
        disabled={isRunning}
        className={`w-full flex items-center justify-center gap-2 py-2 rounded font-mono text-[12px] font-medium transition-colors ${
          isRunning
            ? 'bg-accent-blue/20 text-accent-blue border border-accent-blue/30 cursor-wait'
            : 'bg-accent-green/10 text-accent-green border border-accent-green/30 hover:bg-accent-green/20'
        }`}
      >
        <Play size={12} />
        {isRunning ? 'Running…' : 'Run Backtest'}
      </button>
    </div>
  )
}
