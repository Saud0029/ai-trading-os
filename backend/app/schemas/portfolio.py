from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class PerformanceAnalytics(BaseModel):
    sharpe_ratio: Optional[float] = None
    sortino_ratio: Optional[float] = None
    calmar_ratio: Optional[float] = None
    profit_factor: Optional[float] = None
    expectancy: Optional[Decimal] = None
    max_drawdown_pct: float = 0.0
    recovery_factor: Optional[float] = None
    cagr: Optional[float] = None
    window: str


class DrawdownSummary(BaseModel):
    max_drawdown_pct: float
    max_drawdown_usd: Decimal
    current_drawdown_pct: float
    current_drawdown_usd: Decimal
    drawdown_duration_bars: int


class DrawdownPoint(BaseModel):
    timestamp: str
    drawdown_pct: float
    equity: Decimal


class DrawdownReport(BaseModel):
    summary: DrawdownSummary
    curve: list[DrawdownPoint]
    window: str


class TradeStatistics(BaseModel):
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_win_usd: Optional[Decimal] = None
    avg_loss_usd: Optional[Decimal] = None
    largest_win_usd: Optional[Decimal] = None
    largest_loss_usd: Optional[Decimal] = None
    max_consecutive_wins: int
    max_consecutive_losses: int
    avg_hold_duration_hours: Optional[float] = None
    window: str


class StrategyAllocation(BaseModel):
    strategy_id: str
    strategy_name: str
    position_value: Decimal
    open_risk: Decimal
    pct_of_equity: float
    open_trade_count: int


class StrategyComparison(BaseModel):
    strategy_id: str
    strategy_name: str
    total_trades: int
    win_rate: float
    total_pnl: Decimal
    sharpe_ratio: Optional[float] = None
    profit_factor: Optional[float] = None
    max_drawdown_pct: float = 0.0
    expectancy: Optional[Decimal] = None
    window: str


class ConstraintViolation(BaseModel):
    name: str
    current_value: float
    limit: float
    breached: bool
    description: str


class SymbolExposure(BaseModel):
    symbol: str
    value: Decimal
    pct_of_equity: float
    sector: str


class StrategyExposure(BaseModel):
    strategy_id: str
    value: Decimal
    pct_of_equity: float


class SectorExposure(BaseModel):
    sector: str
    value: Decimal
    pct_of_equity: float


class ExposureReport(BaseModel):
    by_symbol: list[SymbolExposure]
    by_strategy: list[StrategyExposure]
    by_sector: list[SectorExposure]
    constraint_violations: list[ConstraintViolation]


class PortfolioOverview(BaseModel):
    equity: Decimal
    account_balance: Decimal
    unrealized_pnl: Decimal
    realized_pnl: Decimal
    total_pnl: Decimal
    open_position_count: int
    total_trade_count: int
    performance: PerformanceAnalytics
    drawdown: DrawdownSummary
    stats: TradeStatistics
    allocation: list[StrategyAllocation]
    constraint_violations: list[ConstraintViolation]
    window: str
    computed_at: datetime
