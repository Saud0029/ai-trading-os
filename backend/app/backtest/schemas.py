from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class SweepConfig(BaseModel):
    param_grid: dict[str, list[Any]]  # {"rsi_period": [10, 14, 20], "overbought": [65, 70, 75]}
    max_concurrent: int = 4


class WalkForwardConfig(BaseModel):
    window_count: int = 4
    in_sample_ratio: float = 0.7
    step_size_days: int | None = None


class BacktestConfig(BaseModel):
    # Identity
    run_name: str | None = None
    tags: list[str] = Field(default_factory=list)
    run_version: str = "10.0.0"

    # Market data
    symbol: str
    timeframe: str
    start_date: datetime
    end_date: datetime

    # Strategy selection
    strategy: str | None = None  # single run: strategy name
    strategies: list[str] = Field(default_factory=list)  # portfolio run
    strategy_params: dict[str, Any] = Field(default_factory=dict)

    # Capital
    initial_capital: float = 10_000.0
    capital_per_strategy: dict[str, float] = Field(default_factory=dict)

    # AI
    ai_enabled: bool = False

    # Execution realism
    commission_percent: float = 0.1
    slippage_bps: float = 5.0
    spread_bps: float = 2.0
    partial_fill_enabled: bool = False
    market_impact_enabled: bool = False

    # Warmup
    warmup_bars: int = 50

    # Session filter
    session_start: str | None = None  # "09:30"
    session_end: str | None = None  # "16:00"
    timezone: str = "UTC"

    # Reproducibility
    random_seed: int = 42

    # Queue
    priority: int = 5
    max_runtime_minutes: int = 60

    # Sweep/walk-forward configs
    sweep_config: SweepConfig | None = None
    walk_forward_config: WalkForwardConfig | None = None


class OHLCVBar(BaseModel):
    """Lightweight bar used in engine — distinct from DB ORM model."""

    symbol: str
    timeframe: str
    open_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    source: str = "binance_testnet"
    is_partial: bool = False


class TradeRecord(BaseModel):
    """Per-trade record stored in backtest_runs.trades JSONB."""

    entry_time: datetime
    exit_time: datetime | None
    symbol: str
    side: str  # "long" | "short"
    fill_price: float
    exit_price: float | None
    size: float
    pnl: float
    commission: float
    slippage_applied: float
    is_winner: bool


class EquityPoint(BaseModel):
    """Single point in the equity curve."""

    ts: datetime
    equity: float
    drawdown_pct: float


class BacktestMetrics(BaseModel):
    """Computed metrics from a completed backtest run."""

    net_return_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    max_drawdown_pct: float
    max_drawdown_duration_bars: int
    win_rate_pct: float
    profit_factor: float
    total_trades: int
    avg_trade: float
    largest_win: float
    largest_loss: float
    recovery_factor: float
    cagr: float | None
    initial_capital: float
    final_equity: float
