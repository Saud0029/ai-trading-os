from decimal import Decimal

from pydantic import BaseModel


class PnLSummary(BaseModel):
    realized_pnl: Decimal
    unrealized_pnl: Decimal
    total_pnl: Decimal
    daily_pnl: Decimal
    account_balance: Decimal
    equity: Decimal
    open_position_count: int
    total_trade_count: int


class EquityPoint(BaseModel):
    timestamp: str
    equity: Decimal
    cumulative_pnl: Decimal


class DailyPnLPoint(BaseModel):
    date: str
    pnl: Decimal
    trade_count: int


class PnLHistoryResponse(BaseModel):
    equity_curve: list[EquityPoint]
    daily_pnl: list[DailyPnLPoint]
    initial_balance: Decimal
