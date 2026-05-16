from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

MAX_RISK_PER_TRADE = Decimal("0.02")
MAX_DAILY_LOSS = Decimal("0.05")
MAX_SIMULTANEOUS_TRADES = 10


@dataclass
class RiskCheckResult:
    approved: bool
    reason: Optional[str] = None


class RiskEngine:
    def __init__(
        self,
        max_risk_per_trade: Decimal = MAX_RISK_PER_TRADE,
        max_daily_loss: Decimal = MAX_DAILY_LOSS,
        max_simultaneous_trades: int = MAX_SIMULTANEOUS_TRADES,
    ) -> None:
        self.max_risk_per_trade = max_risk_per_trade
        self.max_daily_loss = max_daily_loss
        self.max_simultaneous_trades = max_simultaneous_trades

    def check_new_trade(
        self,
        account_balance: Decimal,
        trade_risk_amount: Decimal,
        daily_loss: Decimal,
        open_trade_count: int,
    ) -> RiskCheckResult:
        if open_trade_count >= self.max_simultaneous_trades:
            return RiskCheckResult(
                approved=False,
                reason=f"Max simultaneous trades reached ({self.max_simultaneous_trades})",
            )
        if account_balance > 0:
            daily_loss_pct = abs(daily_loss) / account_balance
            if daily_loss_pct >= self.max_daily_loss:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Daily loss limit reached ({daily_loss_pct:.1%} >= {self.max_daily_loss:.1%})",
                )
            trade_risk_pct = trade_risk_amount / account_balance
            if trade_risk_pct > self.max_risk_per_trade:
                return RiskCheckResult(
                    approved=False,
                    reason=f"Trade risk too high ({trade_risk_pct:.1%} > {self.max_risk_per_trade:.1%})",
                )
        return RiskCheckResult(approved=True)


risk_engine = RiskEngine()
