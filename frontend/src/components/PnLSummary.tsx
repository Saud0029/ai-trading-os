import type { PnLSummary } from '@/lib/api'

interface Props {
  data: PnLSummary | null
  loading: boolean
}

function fmt(val: string | undefined, decimals = 2): string {
  if (val == null) return '—'
  const n = parseFloat(val)
  return (n >= 0 ? '+' : '') + n.toFixed(decimals)
}

function fmtPlain(val: string | undefined, decimals = 2): string {
  if (val == null) return '—'
  return parseFloat(val).toFixed(decimals)
}

function pnlColor(val: string | undefined): string {
  if (val == null) return 'text-slate-400'
  return parseFloat(val) >= 0 ? 'text-accent-green' : 'text-accent-red'
}

export function PnLSummary({ data, loading }: Props) {
  return (
    <div className="panel p-5">
      <span className="panel-header block mb-4">P&L Summary</span>

      {loading && !data && (
        <div className="space-y-2">
          {[1, 2, 3].map(i => (
            <div key={i} className="h-8 bg-surface-700 rounded animate-pulse" />
          ))}
        </div>
      )}

      {data && (
        <div className="space-y-1">
          <Row
            label="Account Balance"
            value={`$${fmtPlain(data.account_balance)}`}
            valueClass="text-slate-200"
          />
          <Row
            label="Equity"
            value={`$${fmtPlain(data.equity)}`}
            valueClass="text-slate-200"
          />
          <div className="border-t border-border-subtle my-2" />
          <Row
            label="Total P&L"
            value={`$${fmt(data.total_pnl)}`}
            valueClass={pnlColor(data.total_pnl)}
          />
          <Row
            label="Unrealized"
            value={`$${fmt(data.unrealized_pnl)}`}
            valueClass={pnlColor(data.unrealized_pnl)}
          />
          <Row
            label="Realized"
            value={`$${fmt(data.realized_pnl)}`}
            valueClass={pnlColor(data.realized_pnl)}
          />
          <Row
            label="Daily P&L"
            value={`$${fmt(data.daily_pnl)}`}
            valueClass={pnlColor(data.daily_pnl)}
          />
          <div className="border-t border-border-subtle my-2" />
          <Row label="Open Positions" value={String(data.open_position_count)} valueClass="text-slate-300" />
          <Row label="Total Trades" value={String(data.total_trade_count)} valueClass="text-slate-300" />
        </div>
      )}
    </div>
  )
}

function Row({ label, value, valueClass }: { label: string; value: string; valueClass: string }) {
  return (
    <div className="flex items-center justify-between py-1">
      <span className="font-mono text-[11px] text-slate-500">{label}</span>
      <span className={`font-mono text-[13px] font-medium ${valueClass}`}>{value}</span>
    </div>
  )
}
