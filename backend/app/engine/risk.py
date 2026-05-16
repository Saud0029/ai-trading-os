from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

# ── Limits ──────────────────────────────────────────────────────────────────

MAX_RISK_PER_TRADE = Decimal("0.02")       # 2% per trade
MAX_DAILY_LOSS = Decimal("0.05")           # 5% daily drawdown
MAX_SIMULTANEOUS_TRADES = 10
MAX_PORTFOLIO_EXPOSURE = Decimal("0.80")   # 80% of equity in positions
MAX_SYMBOL_EXPOSURE = Decimal("0.30")      # 30% of equity per symbol
WARNING_THRESHOLD = Decimal("0.80")        # emit warning at 80% of any limit


# ── Result types ─────────────────────────────────────────────────────────────

@dataclass
class RiskCheckResult:
    approved: bool
    reason: str | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class RiskSnapshot:
    """Full portfolio risk state, computed on demand."""

    risk_score: int                           # 0–100 (100 = lowest risk)
    risk_level: str                           # LOW | MEDIUM | HIGH | CRITICAL
    daily_pnl: Decimal
    daily_loss_pct: Decimal                   # as fraction (negative = loss)
    daily_limit_used_pct: Decimal             # fraction of 5% limit consumed
    open_trade_count: int
    max_simultaneous_trades: int
    open_risk_amount: Decimal                 # total $ at risk if all stops hit
    open_risk_pct: Decimal                    # open_risk_amount / equity
    total_exposure: Decimal                   # sum of position market values
    total_exposure_pct: Decimal               # total_exposure / equity
    symbol_exposure: dict[str, Decimal]       # symbol → position market value
    strategy_trade_counts: dict[str, int]     # strategy_id → open trade count
    warnings: list[str]
    alerts: list[str]
    computed_at: datetime


# ── Portfolio risk calculator ─────────────────────────────────────────────────

class PortfolioRiskCalculator:
    """Computes a full RiskSnapshot from current account and position state."""

    def compute_snapshot(
        self,
        *,
        account_balance: Decimal,
        unrealized_pnl: Decimal,
        daily_pnl: Decimal,
        open_trades: list[Any],
        positions: list[Any],
    ) -> RiskSnapshot:
        equity = account_balance + unrealized_pnl
        safe_equity = equity if equity > 0 else Decimal("1")

        # ── Daily loss ──────────────────────────────────────────────────────
        daily_loss_pct = daily_pnl / account_balance if account_balance > 0 else Decimal("0")
        daily_limit_used_pct = abs(min(daily_loss_pct, Decimal("0"))) / MAX_DAILY_LOSS

        # ── Open risk + strategy counts ─────────────────────────────────────
        open_risk = Decimal("0")
        strategy_counts: dict[str, int] = {}
        for trade in open_trades:
            sid = str(trade.strategy_id) if trade.strategy_id else "_manual"
            strategy_counts[sid] = strategy_counts.get(sid, 0) + 1
            if trade.stop_loss is not None:
                if trade.side == "long":
                    risk = (trade.entry_price - trade.stop_loss) * trade.quantity
                else:
                    risk = (trade.stop_loss - trade.entry_price) * trade.quantity
                open_risk += max(risk, Decimal("0"))

        open_risk_pct = open_risk / safe_equity

        # ── Exposure ────────────────────────────────────────────────────────
        symbol_exposure: dict[str, Decimal] = {}
        total_exposure = Decimal("0")
        for pos in positions:
            val = pos.quantity * pos.current_price
            symbol_exposure[pos.symbol] = val
            total_exposure += val
        total_exposure_pct = total_exposure / safe_equity

        open_count = len(open_trades)

        # ── Warnings and alerts ─────────────────────────────────────────────
        warnings: list[str] = []
        alerts: list[str] = []

        if daily_limit_used_pct >= Decimal("1"):
            alerts.append(
                f"Daily loss limit reached: {abs(daily_loss_pct) * 100:.1f}% of balance lost"
            )
        elif daily_limit_used_pct >= WARNING_THRESHOLD:
            warnings.append(
                f"Daily loss approaching limit: {abs(daily_loss_pct) * 100:.1f}% / 5.0%"
            )

        if open_count >= MAX_SIMULTANEOUS_TRADES:
            alerts.append(f"Max simultaneous trades reached: {open_count}/{MAX_SIMULTANEOUS_TRADES}")
        elif open_count >= int(MAX_SIMULTANEOUS_TRADES * float(WARNING_THRESHOLD)):
            warnings.append(f"Trade count near limit: {open_count}/{MAX_SIMULTANEOUS_TRADES}")

        if total_exposure_pct >= MAX_PORTFOLIO_EXPOSURE:
            alerts.append(
                f"Portfolio exposure limit reached: {total_exposure_pct * 100:.1f}% of equity"
            )
        elif total_exposure_pct >= MAX_PORTFOLIO_EXPOSURE * WARNING_THRESHOLD:
            warnings.append(
                f"Portfolio exposure near limit: {total_exposure_pct * 100:.1f}% of equity"
            )

        for sym, val in symbol_exposure.items():
            sym_pct = val / safe_equity
            if sym_pct >= MAX_SYMBOL_EXPOSURE:
                alerts.append(f"{sym} exposure limit reached: {sym_pct * 100:.1f}% of equity")
            elif sym_pct >= MAX_SYMBOL_EXPOSURE * WARNING_THRESHOLD:
                warnings.append(f"{sym} exposure near limit: {sym_pct * 100:.1f}% of equity")

        # ── Risk score 0–100 ────────────────────────────────────────────────
        daily_loss_factor = min(float(daily_limit_used_pct), 1.0)
        trade_count_factor = min(open_count / MAX_SIMULTANEOUS_TRADES, 1.0)
        open_risk_factor = min(float(open_risk_pct) / 0.10, 1.0)
        exposure_factor = min(float(total_exposure_pct / MAX_PORTFOLIO_EXPOSURE), 1.0)

        score = (
            100
            - int(daily_loss_factor * 40)
            - int(trade_count_factor * 20)
            - int(open_risk_factor * 20)
            - int(exposure_factor * 20)
        )
        score = max(0, score)

        if score >= 80:
            risk_level = "LOW"
        elif score >= 60:
            risk_level = "MEDIUM"
        elif score >= 40:
            risk_level = "HIGH"
        else:
            risk_level = "CRITICAL"

        return RiskSnapshot(
            risk_score=score,
            risk_level=risk_level,
            daily_pnl=daily_pnl,
            daily_loss_pct=daily_loss_pct,
            daily_limit_used_pct=daily_limit_used_pct,
            open_trade_count=open_count,
            max_simultaneous_trades=MAX_SIMULTANEOUS_TRADES,
            open_risk_amount=open_risk,
            open_risk_pct=open_risk_pct,
            total_exposure=total_exposure,
            total_exposure_pct=total_exposure_pct,
            symbol_exposure=symbol_exposure,
            strategy_trade_counts=strategy_counts,
            warnings=warnings,
            alerts=alerts,
            computed_at=datetime.now(timezone.utc),
        )


# ── Risk engine ───────────────────────────────────────────────────────────────

class RiskEngine:
    def __init__(
        self,
        max_risk_per_trade: Decimal = MAX_RISK_PER_TRADE,
        max_daily_loss: Decimal = MAX_DAILY_LOSS,
        max_simultaneous_trades: int = MAX_SIMULTANEOUS_TRADES,
        max_portfolio_exposure: Decimal = MAX_PORTFOLIO_EXPOSURE,
        max_symbol_exposure: Decimal = MAX_SYMBOL_EXPOSURE,
    ) -> None:
        self.max_risk_per_trade = max_risk_per_trade
        self.max_daily_loss = max_daily_loss
        self.max_simultaneous_trades = max_simultaneous_trades
        self.max_portfolio_exposure = max_portfolio_exposure
        self.max_symbol_exposure = max_symbol_exposure

    def check_new_trade(
        self,
        account_balance: Decimal,
        trade_risk_amount: Decimal,
        daily_loss: Decimal,
        open_trade_count: int,
        *,
        symbol: str | None = None,
        strategy_open_count: int = 0,
        strategy_max_trades: int | None = None,
        positions: list[Any] | None = None,
        unrealized_pnl: Decimal = Decimal("0"),
    ) -> RiskCheckResult:
        equity = account_balance + unrealized_pnl
        safe_equity = equity if equity > 0 else Decimal("1")
        warnings: list[str] = []

        # 1. Max simultaneous trades
        if open_trade_count >= self.max_simultaneous_trades:
            return RiskCheckResult(
                approved=False,
                reason=f"Max simultaneous trades reached ({self.max_simultaneous_trades})",
            )
        if open_trade_count / self.max_simultaneous_trades >= float(WARNING_THRESHOLD):
            warnings.append(
                f"Trade count near limit: {open_trade_count}/{self.max_simultaneous_trades}"
            )

        # 2. Daily loss
        if account_balance > 0:
            daily_loss_pct = abs(min(daily_loss, Decimal("0"))) / account_balance
            if daily_loss_pct >= self.max_daily_loss:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Daily loss limit reached ({daily_loss_pct:.1%} >= {self.max_daily_loss:.1%})",
                )
            if daily_loss_pct >= self.max_daily_loss * WARNING_THRESHOLD:
                warnings.append(f"Daily loss near limit: {daily_loss_pct:.1%}")

        # 3. Per-trade risk
        if account_balance > 0:
            trade_risk_pct = trade_risk_amount / account_balance
            if trade_risk_pct > self.max_risk_per_trade:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Trade risk too high ({trade_risk_pct:.1%} > {self.max_risk_per_trade:.1%})",
                )
            if trade_risk_pct > self.max_risk_per_trade * WARNING_THRESHOLD:
                warnings.append(f"Trade risk near limit: {trade_risk_pct:.1%}")

        # 4. Strategy-level trade count
        if strategy_max_trades is not None and strategy_open_count >= strategy_max_trades:
            return RiskCheckResult(
                approved=False,
                reason=f"Strategy max trades reached ({strategy_max_trades})",
            )

        # 5. Symbol exposure (current positions before adding new trade)
        if symbol and positions:
            sym_val = sum(
                p.quantity * p.current_price for p in positions if p.symbol == symbol
            )
            sym_pct = sym_val / safe_equity
            if sym_pct >= self.max_symbol_exposure:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Symbol exposure limit reached for {symbol} ({sym_pct:.1%})",
                )
            if sym_pct >= self.max_symbol_exposure * WARNING_THRESHOLD:
                warnings.append(f"{symbol} exposure near limit: {sym_pct:.1%}")

        # 6. Portfolio exposure (current positions before adding new trade)
        if positions:
            total_val = sum(p.quantity * p.current_price for p in positions)
            exposure_pct = total_val / safe_equity
            if exposure_pct >= self.max_portfolio_exposure:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Portfolio exposure limit reached ({exposure_pct:.1%})",
                )
            if exposure_pct >= self.max_portfolio_exposure * WARNING_THRESHOLD:
                warnings.append(f"Portfolio exposure near limit: {exposure_pct:.1%}")

        return RiskCheckResult(approved=True, warnings=warnings)


risk_engine = RiskEngine()
portfolio_risk_calculator = PortfolioRiskCalculator()
