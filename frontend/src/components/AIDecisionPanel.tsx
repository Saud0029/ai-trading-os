import { useState } from 'react'
import { Brain, ChevronDown, ChevronRight, Filter } from 'lucide-react'
import { AIConfidenceDisplay } from '@/components/AIConfidenceDisplay'
import { useAIDecisions } from '@/hooks/useAIDecisions'
import { AIDecision, AIRecommendation } from '@/lib/api'

function recColor(rec: AIRecommendation): string {
  if (rec === 'proceed') return 'text-accent-green'
  if (rec === 'hold') return 'text-yellow-400'
  return 'text-red-400'
}

function RecBadge({ rec }: { rec: AIRecommendation }) {
  return (
    <span
      className={`font-mono text-[10px] font-bold uppercase px-1.5 py-0.5 rounded border ${
        rec === 'proceed'
          ? 'border-accent-green/30 bg-accent-green/10 text-accent-green'
          : rec === 'hold'
            ? 'border-yellow-500/30 bg-yellow-500/10 text-yellow-400'
            : 'border-red-500/30 bg-red-500/10 text-red-400'
      }`}
    >
      {rec}
    </span>
  )
}

function DecisionRow({ d }: { d: AIDecision }) {
  const [open, setOpen] = useState(false)
  return (
    <>
      <tr
        className="border-b border-border-subtle hover:bg-surface-800/40 cursor-pointer"
        onClick={() => setOpen((v) => !v)}
      >
        <td className="px-3 py-2 font-mono text-[11px] text-slate-400">
          {new Date(d.created_at).toLocaleTimeString()}
        </td>
        <td className="px-3 py-2 font-mono text-[12px] text-slate-200">{d.symbol}</td>
        <td className="px-3 py-2 font-mono text-[11px] text-slate-400">{d.strategy_name}</td>
        <td className="px-3 py-2">
          <span
            className={`font-mono text-[11px] font-bold ${
              d.signal_direction === 'buy' ? 'text-accent-green' : 'text-red-400'
            }`}
          >
            {d.signal_direction.toUpperCase()}
          </span>
        </td>
        <td className="px-3 py-2">
          <RecBadge rec={d.recommendation} />
        </td>
        <td className="px-3 py-2 w-32">
          <AIConfidenceDisplay score={d.confidence_score} />
        </td>
        <td className="px-3 py-2 font-mono text-[10px] text-slate-500">{d.provider}</td>
        <td className="px-3 py-2 text-slate-600">
          {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        </td>
      </tr>
      {open && (
        <tr className="bg-surface-900/60 border-b border-border-subtle">
          <td colSpan={8} className="px-4 py-3 space-y-2">
            <p className="font-mono text-[11px] text-slate-300">{d.reasoning}</p>
            <div className="flex flex-wrap gap-3 font-mono text-[10px] text-slate-500">
              {d.risk_flags.length > 0 && (
                <span>flags: <span className="text-yellow-400">{d.risk_flags.join(', ')}</span></span>
              )}
              <span>gate: <span className={d.rule_gate_passed ? 'text-accent-green' : 'text-red-400'}>{d.rule_gate_passed ? 'pass' : 'fail'}</span></span>
              <span>risk: <span className={d.risk_engine_passed === true ? 'text-accent-green' : d.risk_engine_passed === false ? 'text-red-400' : 'text-slate-600'}>{d.risk_engine_passed === null ? '—' : d.risk_engine_passed ? 'pass' : 'fail'}</span></span>
              <span>executed: <span className={d.executed ? 'text-accent-green' : 'text-slate-600'}>{d.executed ? 'yes' : 'no'}</span></span>
            </div>
          </td>
        </tr>
      )}
    </>
  )
}

export function AIDecisionPanel() {
  const [symbol, setSymbol] = useState('')
  const [recommendation, setRecommendation] = useState('')
  const { items, total, loading } = useAIDecisions(
    { symbol: symbol || undefined, recommendation: recommendation || undefined, page_size: 20 },
    8_000,
  )

  return (
    <div className="panel">
      <div className="panel-header flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Brain size={14} className="text-accent-blue" />
          <span className="panel-title">AI Decisions</span>
          <span className="font-mono text-[10px] text-slate-600 ml-1">{total} total</span>
        </div>
        <div className="flex items-center gap-2">
          <Filter size={11} className="text-slate-600" />
          <select
            className="bg-surface-800 border border-border-subtle rounded text-[11px] font-mono text-slate-400 px-1.5 py-0.5"
            value={symbol}
            onChange={(e) => setSymbol(e.target.value)}
          >
            <option value="">All symbols</option>
            {['BTC/USDT', 'ETH/USDT', 'BNB/USDT', 'SOL/USDT'].map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>
          <select
            className="bg-surface-800 border border-border-subtle rounded text-[11px] font-mono text-slate-400 px-1.5 py-0.5"
            value={recommendation}
            onChange={(e) => setRecommendation(e.target.value)}
          >
            <option value="">All</option>
            <option value="proceed">Proceed</option>
            <option value="hold">Hold</option>
            <option value="reject">Reject</option>
          </select>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr className="border-b border-border-subtle">
              {['Time', 'Symbol', 'Strategy', 'Dir', 'Decision', 'Confidence', 'Provider', ''].map(
                (h) => (
                  <th
                    key={h}
                    className="px-3 py-2 text-left font-mono text-[10px] text-slate-600 uppercase tracking-wider"
                  >
                    {h}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {loading && items.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-3 py-6 text-center font-mono text-[11px] text-slate-600">
                  Loading…
                </td>
              </tr>
            ) : items.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-3 py-6 text-center font-mono text-[11px] text-slate-600">
                  No decisions yet — agents will populate this as they run
                </td>
              </tr>
            ) : (
              items.map((d) => <DecisionRow key={d.decision_id} d={d} />)
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
