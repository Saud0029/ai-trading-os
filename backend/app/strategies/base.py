from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, ClassVar, Optional

from pydantic import BaseModel


class StrategyState(str, Enum):
    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"
    ERROR = "error"


@dataclass
class Candle:
    timestamp: datetime
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: Decimal


@dataclass
class Signal:
    action: str  # "buy" | "sell" | "hold"
    symbol: str
    confidence: float = 1.0
    entry_price: Optional[Decimal] = None
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    metadata: dict[str, Any] = field(default_factory=dict)


class StrategyConfig(BaseModel):
    strategy_id: str
    impl: str
    symbol: str
    timeframe: str = "1h"
    enabled: bool = True
    params: dict[str, Any] = {}
    max_open_trades: int = 1


class BaseStrategy(ABC):
    NAME: ClassVar[str]
    VERSION: ClassVar[str] = "1.0.0"

    def __init__(self, config: StrategyConfig) -> None:
        self.config = config
        self.state: StrategyState = StrategyState.STOPPED
        self._total_trades: int = 0
        self._wins: int = 0
        self._total_pnl: Decimal = Decimal("0")
        self._gross_profit: Decimal = Decimal("0")
        self._gross_loss: Decimal = Decimal("0")
        self._running_equity: Decimal = Decimal("0")
        self._peak_equity: Decimal = Decimal("0")
        self._max_drawdown: Decimal = Decimal("0")
        self._returns: list[Decimal] = []

    # ── Lifecycle ──────────────────────────────────────────────────────────

    def start(self) -> None:
        self.state = StrategyState.RUNNING

    def stop(self) -> None:
        self.state = StrategyState.STOPPED

    def pause(self) -> None:
        if self.state == StrategyState.RUNNING:
            self.state = StrategyState.PAUSED

    def resume(self) -> None:
        if self.state == StrategyState.PAUSED:
            self.state = StrategyState.RUNNING

    # ── Analysis ───────────────────────────────────────────────────────────

    @abstractmethod
    def analyze(self, candles: list[Candle]) -> Signal: ...

    # ── Metrics ────────────────────────────────────────────────────────────

    def record_trade(self, pnl: Decimal) -> None:
        self._total_trades += 1
        self._total_pnl += pnl
        self._returns.append(pnl)
        if pnl > 0:
            self._wins += 1
            self._gross_profit += pnl
        else:
            self._gross_loss += pnl
        self._running_equity += pnl
        if self._running_equity > self._peak_equity:
            self._peak_equity = self._running_equity
        if self._peak_equity > 0:
            dd = (self._peak_equity - self._running_equity) / self._peak_equity
            if dd > self._max_drawdown:
                self._max_drawdown = dd

    @property
    def win_rate(self) -> float:
        return self._wins / self._total_trades if self._total_trades > 0 else 0.0

    @property
    def profit_factor(self) -> float:
        if self._gross_loss == 0:
            return float("inf") if self._gross_profit > 0 else 0.0
        return float(self._gross_profit / abs(self._gross_loss))

    @property
    def sharpe_ratio(self) -> float:
        if len(self._returns) < 2:
            return 0.0
        floats = [float(r) for r in self._returns]
        n = len(floats)
        mean = sum(floats) / n
        variance = sum((x - mean) ** 2 for x in floats) / (n - 1)
        std = math.sqrt(variance)
        if std == 0:
            return 0.0
        return (mean / std) * math.sqrt(n)

    @property
    def avg_trade(self) -> Decimal:
        if self._total_trades == 0:
            return Decimal("0")
        return self._total_pnl / self._total_trades

    def get_metrics(self) -> dict[str, Any]:
        return {
            "strategy_id": self.config.strategy_id,
            "impl": self.NAME,
            "symbol": self.config.symbol,
            "timeframe": self.config.timeframe,
            "state": self.state.value,
            "params": self.config.params,
            "total_trades": self._total_trades,
            "win_rate": round(self.win_rate, 4),
            "total_profit": str(self._total_pnl.quantize(Decimal("0.01"))),
            "max_drawdown": str(self._max_drawdown.quantize(Decimal("0.0001"))),
            "profit_factor": round(min(self.profit_factor, 9999.0), 4),
            "sharpe_ratio": round(self.sharpe_ratio, 4),
            "avg_trade": str(self.avg_trade.quantize(Decimal("0.01"))),
        }
