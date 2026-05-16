from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class RiskSnapshotOut(BaseModel):
    risk_score: int
    risk_level: str
    daily_pnl: Decimal
    daily_loss_pct: Decimal
    daily_limit_used_pct: Decimal
    open_trade_count: int
    max_simultaneous_trades: int
    open_risk_amount: Decimal
    open_risk_pct: Decimal
    total_exposure: Decimal
    total_exposure_pct: Decimal
    symbol_exposure: dict[str, Decimal]
    strategy_trade_counts: dict[str, int]
    warnings: list[str]
    alerts: list[str]
    computed_at: datetime


class RiskConfigOut(BaseModel):
    max_risk_per_trade_pct: Decimal
    max_daily_loss_pct: Decimal
    max_simultaneous_trades: int
    max_portfolio_exposure_pct: Decimal
    max_symbol_exposure_pct: Decimal
    warning_threshold_pct: Decimal
