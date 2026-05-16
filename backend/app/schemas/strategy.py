from typing import Any

from pydantic import BaseModel, field_validator


class StrategyCreateRequest(BaseModel):
    impl: str
    symbol: str
    timeframe: str = "1h"
    params: dict[str, Any] = {}
    max_open_trades: int = 1

    @field_validator("impl")
    @classmethod
    def impl_must_be_registered(cls, v: str) -> str:
        import app.strategies  # noqa: F401 — ensures registration
        from app.strategies.registry import list_all

        available = list_all()
        if v not in available:
            raise ValueError(f"Unknown impl '{v}'. Available: {available}")
        return v


class StrategyOut(BaseModel):
    strategy_id: str
    impl: str
    symbol: str
    timeframe: str
    state: str
    params: dict[str, Any]
    total_trades: int
    win_rate: float
    total_profit: str
    max_drawdown: str
    profit_factor: float
    sharpe_ratio: float
    avg_trade: str


class StrategySignalOut(BaseModel):
    strategy_id: str
    action: str
    symbol: str
    confidence: float
    metadata: dict[str, Any]
