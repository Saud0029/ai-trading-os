import { useState } from 'react'
import { api, type StrategyMetrics } from '@/lib/api'
import { StrategyCard } from './StrategyCard'

const IMPLS = ['rsi', 'ema_crossover', 'macd', 'breakout', 'vwap', 'momentum']
const SYMBOLS = ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT']

interface Props {
  strategies: StrategyMetrics[]
  loading: boolean
  onUpdate: () => void
}

export function ActiveStrategiesPanel({ strategies, loading, onUpdate }: Props) {
  const [showForm, setShowForm] = useState(false)
  const [impl, setImpl] = useState('rsi')
  const [symbol, setSymbol] = useState('BTC/USDT')
  const [creating, setCreating] = useState(false)

  const handleCreate = async () => {
    setCreating(true)
    try {
      await api.strategies.create({ impl, symbol })
      setShowForm(false)
      onUpdate()
    } catch { /* surface via toast in later phase */ }
    finally { setCreating(false) }
  }

  const running = strategies.filter(s => s.state === 'running').length
  const paused = strategies.filter(s => s.state === 'paused').length

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <span className="panel-header block">Strategies</span>
          <div className="flex gap-2 mt-1">
            {running > 0 && (
              <span className="font-mono text-[10px] text-accent-green">{running} running</span>
            )}
            {paused > 0 && (
              <span className="font-mono text-[10px] text-accent-amber">{paused} paused</span>
            )}
            {strategies.length === 0 && !loading && (
              <span className="font-mono text-[10px] text-slate-600">none active</span>
            )}
          </div>
        </div>
        <button
          onClick={() => setShowForm(v => !v)}
          className="tag bg-accent-blue/10 text-accent-blue border border-accent-blue/25 hover:bg-accent-blue/20 transition-colors cursor-pointer"
        >
          + Add
        </button>
      </div>

      {/* Quick-add form */}
      {showForm && (
        <div className="mb-4 p-3 bg-surface-700 rounded-lg border border-border-subtle space-y-2 animate-fade-in">
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="font-mono text-[10px] text-slate-500 block mb-1">Strategy</label>
              <select
                value={impl}
                onChange={e => setImpl(e.target.value)}
                className="w-full bg-surface-800 border border-border-subtle rounded px-2 py-1 font-mono text-[12px] text-slate-300 focus:outline-none focus:border-accent-blue/50"
              >
                {IMPLS.map(i => <option key={i} value={i}>{i}</option>)}
              </select>
            </div>
            <div>
              <label className="font-mono text-[10px] text-slate-500 block mb-1">Symbol</label>
              <select
                value={symbol}
                onChange={e => setSymbol(e.target.value)}
                className="w-full bg-surface-800 border border-border-subtle rounded px-2 py-1 font-mono text-[12px] text-slate-300 focus:outline-none focus:border-accent-blue/50"
              >
                {SYMBOLS.map(s => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
          </div>
          <div className="flex gap-2">
            <button
              onClick={handleCreate}
              disabled={creating}
              className="flex-1 py-1.5 font-mono text-[11px] text-accent-green border border-accent-green/25 rounded hover:bg-accent-green/10 transition-colors disabled:opacity-40"
            >
              {creating ? 'Starting…' : 'Start Strategy'}
            </button>
            <button
              onClick={() => setShowForm(false)}
              className="py-1.5 px-3 font-mono text-[11px] text-slate-500 border border-border-subtle rounded hover:bg-surface-600 transition-colors"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      {/* Strategy cards */}
      {loading && strategies.length === 0 && (
        <div className="space-y-2">
          {[1, 2].map(i => (
            <div key={i} className="h-36 bg-surface-700 rounded-lg animate-pulse" />
          ))}
        </div>
      )}

      {!loading && strategies.length === 0 && !showForm && (
        <div className="flex flex-col items-center justify-center py-8 text-center">
          <div className="w-10 h-10 rounded-full bg-surface-700 border border-border-subtle flex items-center justify-center mb-3">
            <span className="font-mono text-slate-600 text-lg">∑</span>
          </div>
          <p className="font-mono text-xs text-slate-600">No strategies running</p>
          <p className="font-mono text-[10px] text-slate-700 mt-1">Click + Add to start one</p>
        </div>
      )}

      <div className="space-y-3">
        {strategies.map(s => (
          <StrategyCard key={s.strategy_id} strategy={s} onUpdate={onUpdate} />
        ))}
      </div>
    </div>
  )
}
