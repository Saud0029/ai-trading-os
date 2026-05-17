# Phase 8: Portfolio Management & Analytics — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a portfolio management and analytics layer (backend package + API + frontend components) on top of existing trades/positions data, without touching any existing code except `api/router.py`, `lib/api.ts`, `Sidebar.tsx`, and `Dashboard.tsx`.

**Architecture:** New `app/portfolio/` pure-function package; `app/api/portfolio.py` router calls a `PortfolioManager` that queries the DB and delegates to those functions. Frontend adds 7 hooks + 6 components + a new sidebar section.

**Tech Stack:** Python/FastAPI/SQLAlchemy (backend), React/TypeScript/Recharts/Tailwind (frontend), pytest (tests).

---

## File Map

**Create (backend):**
- `backend/app/schemas/portfolio.py`
- `backend/app/portfolio/__init__.py`
- `backend/app/portfolio/time_windows.py`
- `backend/app/portfolio/analytics.py`
- `backend/app/portfolio/drawdown.py`
- `backend/app/portfolio/stats.py`
- `backend/app/portfolio/constraints.py`
- `backend/app/portfolio/allocation.py`
- `backend/app/portfolio/manager.py`
- `backend/app/api/portfolio.py`

**Modify (backend):**
- `backend/app/api/router.py` — add portfolio router

**Create (tests):**
- `backend/tests/test_portfolio_analytics.py`
- `backend/tests/test_portfolio_drawdown.py`
- `backend/tests/test_trade_stats.py`
- `backend/tests/test_portfolio_constraints.py`
- `backend/tests/test_portfolio_api.py`

**Create (frontend):**
- `frontend/src/hooks/usePortfolioOverview.ts`
- `frontend/src/hooks/usePortfolioAnalytics.ts`
- `frontend/src/hooks/useDrawdown.ts`
- `frontend/src/hooks/usePortfolioAllocation.ts`
- `frontend/src/hooks/useStrategyComparison.ts`
- `frontend/src/hooks/usePortfolioStats.ts`
- `frontend/src/hooks/useExposureData.ts`
- `frontend/src/components/PortfolioOverviewPanel.tsx`
- `frontend/src/components/charts/PortfolioAllocationChart.tsx`
- `frontend/src/components/ExposureHeatmap.tsx`
- `frontend/src/components/charts/DrawdownChart.tsx`
- `frontend/src/components/StrategyComparisonTable.tsx`
- `frontend/src/components/AdvancedAnalyticsSection.tsx`

**Modify (frontend):**
- `frontend/src/lib/api.ts` — add portfolio types + `api.portfolio` namespace
- `frontend/src/components/layout/Sidebar.tsx` — add portfolio nav item
- `frontend/src/pages/Dashboard.tsx` — add portfolio section

---

## Task 1: Portfolio Schemas

**Files:**
- Create: `backend/app/schemas/portfolio.py`

- [ ] **Step 1: Create portfolio schemas**

```python
# backend/app/schemas/portfolio.py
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
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/schemas/portfolio.py
git commit -m "feat: add portfolio schemas"
```

---

## Task 2: Time Windows + Performance Analytics

**Files:**
- Create: `backend/app/portfolio/time_windows.py`
- Create: `backend/app/portfolio/analytics.py`
- Create: `backend/app/portfolio/__init__.py`
- Test: `backend/tests/test_portfolio_analytics.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_portfolio_analytics.py
import math
import pytest
from app.portfolio.analytics import (
    sharpe_ratio, sortino_ratio, max_drawdown_pct,
    calmar_ratio, profit_factor, expectancy, recovery_factor, cagr,
)


def test_sharpe_needs_at_least_2_points():
    assert sharpe_ratio([100.0]) is None
    assert sharpe_ratio([]) is None


def test_sharpe_flat_curve_returns_none():
    assert sharpe_ratio([100.0, 100.0, 100.0]) is None


def test_sharpe_growing_curve_positive():
    curve = [100.0 + i for i in range(20)]
    result = sharpe_ratio(curve)
    assert result is not None
    assert result > 0


def test_sortino_needs_downside():
    # all positive returns → no downside → None
    curve = [100.0, 101.0, 102.0, 103.0]
    assert sortino_ratio(curve) is None


def test_sortino_with_losses():
    curve = [100.0, 105.0, 98.0, 103.0, 97.0, 102.0]
    result = sortino_ratio(curve)
    assert result is not None


def test_max_drawdown_empty():
    assert max_drawdown_pct([]) == 0.0


def test_max_drawdown_monotone_up():
    assert max_drawdown_pct([100.0, 110.0, 120.0]) == 0.0


def test_max_drawdown_known_peak_trough():
    # peak=120, trough=90 → dd = 30/120 = 0.25
    result = max_drawdown_pct([100.0, 120.0, 90.0])
    assert abs(result - 0.25) < 0.001


def test_cagr_needs_2_days():
    assert cagr([100.0, 110.0], 1.0) is None


def test_cagr_zero_initial_equity():
    assert cagr([0.0, 110.0], 365.0) is None


def test_cagr_one_year_doubling():
    # doubling in 365 days → CAGR = 1.0 (100%)
    result = cagr([100.0, 200.0], 365.0)
    assert result is not None
    assert abs(result - 1.0) < 0.01


def test_calmar_zero_drawdown_returns_none():
    assert calmar_ratio([100.0, 110.0, 120.0], 400.0) is None


def test_profit_factor_no_losses_returns_none():
    assert profit_factor([10.0, 20.0, 5.0]) is None


def test_profit_factor_known_values():
    # wins=30, losses=10 → pf=3.0
    result = profit_factor([10.0, 20.0, -10.0])
    assert result is not None
    assert abs(result - 3.0) < 0.01


def test_expectancy_empty_returns_none():
    assert expectancy([]) is None


def test_expectancy_known():
    # 2 wins of 10, 1 loss of -10
    # win_rate=2/3, avg_win=10, avg_loss=-10
    # expectancy = 2/3*10 + 1/3*(-10) = 6.667 - 3.333 = 3.333
    result = expectancy([10.0, 10.0, -10.0])
    assert result is not None
    assert abs(result - 3.333) < 0.01


def test_recovery_factor_zero_drawdown_returns_none():
    assert recovery_factor([10.0, 20.0], [100.0, 110.0, 120.0]) is None


def test_recovery_factor_known():
    # pnl_values total = 10, peak=120, dd=0.25, dd_usd=30 → rf = 10/30
    result = recovery_factor([10.0], [100.0, 120.0, 90.0])
    assert result is not None
    assert abs(result - (10.0 / 30.0)) < 0.01
```

- [ ] **Step 2: Run — expect FAIL (module not found)**

```
cd backend && pytest tests/test_portfolio_analytics.py -v 2>&1 | head -20
```

Expected: `ModuleNotFoundError: No module named 'app.portfolio'`

- [ ] **Step 3: Create `__init__.py` and `time_windows.py`**

```python
# backend/app/portfolio/__init__.py
```

```python
# backend/app/portfolio/time_windows.py
from datetime import datetime, timedelta, timezone
from enum import Enum


class TimeWindow(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    ALL = "all"


def window_cutoff(window: TimeWindow) -> datetime:
    now = datetime.now(timezone.utc)
    if window == TimeWindow.DAILY:
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if window == TimeWindow.WEEKLY:
        days_since_monday = now.weekday()
        monday = now - timedelta(days=days_since_monday)
        return monday.replace(hour=0, minute=0, second=0, microsecond=0)
    if window == TimeWindow.MONTHLY:
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return datetime(1970, 1, 1, tzinfo=timezone.utc)
```

- [ ] **Step 4: Create `analytics.py`**

```python
# backend/app/portfolio/analytics.py
import math
from decimal import Decimal
from typing import Optional

from app.schemas.portfolio import PerformanceAnalytics


def _returns(equity_curve: list[float]) -> list[float]:
    return [
        (equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
        for i in range(1, len(equity_curve))
        if equity_curve[i - 1] != 0
    ]


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = _mean(values)
    variance = sum((v - m) ** 2 for v in values) / (len(values) - 1)
    return math.sqrt(variance)


def sharpe_ratio(equity_curve: list[float]) -> Optional[float]:
    rets = _returns(equity_curve)
    if len(rets) < 2:
        return None
    std = _std(rets)
    if std == 0:
        return None
    return round(_mean(rets) / std * math.sqrt(252), 4)


def sortino_ratio(equity_curve: list[float]) -> Optional[float]:
    rets = _returns(equity_curve)
    if len(rets) < 2:
        return None
    downside = [r for r in rets if r < 0]
    if not downside:
        return None
    downside_variance = sum(r ** 2 for r in downside) / len(downside)
    downside_std = math.sqrt(downside_variance)
    if downside_std == 0:
        return None
    return round(_mean(rets) / downside_std * math.sqrt(252), 4)


def max_drawdown_pct(equity_curve: list[float]) -> float:
    if not equity_curve:
        return 0.0
    peak = equity_curve[0]
    max_dd = 0.0
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        if peak > 0:
            dd = (peak - eq) / peak
            if dd > max_dd:
                max_dd = dd
    return round(max_dd, 6)


def cagr(equity_curve: list[float], days_elapsed: float) -> Optional[float]:
    if days_elapsed < 2 or len(equity_curve) < 2:
        return None
    initial = equity_curve[0]
    final = equity_curve[-1]
    if initial <= 0:
        return None
    return round((final / initial) ** (365.0 / days_elapsed) - 1, 6)


def calmar_ratio(equity_curve: list[float], days_elapsed: float) -> Optional[float]:
    c = cagr(equity_curve, days_elapsed)
    mdd = max_drawdown_pct(equity_curve)
    if c is None or mdd == 0:
        return None
    return round(c / mdd, 4)


def profit_factor(pnl_values: list[float]) -> Optional[float]:
    wins = sum(p for p in pnl_values if p > 0)
    losses = abs(sum(p for p in pnl_values if p < 0))
    if losses == 0:
        return None
    return round(wins / losses, 4)


def expectancy(pnl_values: list[float]) -> Optional[float]:
    if not pnl_values:
        return None
    wins = [p for p in pnl_values if p > 0]
    losses = [p for p in pnl_values if p < 0]
    win_rate = len(wins) / len(pnl_values)
    avg_win = sum(wins) / len(wins) if wins else 0.0
    avg_loss = sum(losses) / len(losses) if losses else 0.0
    return round(win_rate * avg_win + (1 - win_rate) * avg_loss, 4)


def recovery_factor(pnl_values: list[float], equity_curve: list[float]) -> Optional[float]:
    if not equity_curve:
        return None
    mdd_pct = max_drawdown_pct(equity_curve)
    if mdd_pct == 0:
        return None
    peak = max(equity_curve)
    mdd_usd = peak * mdd_pct
    if mdd_usd == 0:
        return None
    total_profit = sum(pnl_values)
    return round(total_profit / mdd_usd, 4)


def compute_performance(
    equity_curve: list[float],
    pnl_values: list[float],
    days_elapsed: float,
    window: str,
) -> PerformanceAnalytics:
    mdd = max_drawdown_pct(equity_curve)
    _exp = expectancy(pnl_values)
    return PerformanceAnalytics(
        sharpe_ratio=sharpe_ratio(equity_curve),
        sortino_ratio=sortino_ratio(equity_curve),
        calmar_ratio=calmar_ratio(equity_curve, days_elapsed),
        profit_factor=profit_factor(pnl_values),
        expectancy=Decimal(str(_exp)) if _exp is not None else None,
        max_drawdown_pct=mdd,
        recovery_factor=recovery_factor(pnl_values, equity_curve),
        cagr=cagr(equity_curve, days_elapsed),
        window=window,
    )
```

- [ ] **Step 5: Run tests — expect PASS**

```
cd backend && pytest tests/test_portfolio_analytics.py -v
```

Expected: all 16 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/app/portfolio/ backend/tests/test_portfolio_analytics.py
git commit -m "feat: portfolio time windows + analytics engine"
```

---

## Task 3: Drawdown Tracker

**Files:**
- Create: `backend/app/portfolio/drawdown.py`
- Test: `backend/tests/test_portfolio_drawdown.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_portfolio_drawdown.py
from decimal import Decimal
from app.portfolio.drawdown import compute_drawdown, summary_from_result, to_drawdown_report


def test_empty_input():
    result = compute_drawdown([])
    assert result.max_drawdown_pct == 0.0
    assert result.max_drawdown_usd == 0.0
    assert result.current_drawdown_pct == 0.0
    assert result.drawdown_duration_bars == 0


def test_monotone_increasing_no_drawdown():
    pairs = [("t1", 100.0), ("t2", 110.0), ("t3", 120.0)]
    result = compute_drawdown(pairs)
    assert result.max_drawdown_pct == 0.0
    assert result.max_drawdown_usd == 0.0


def test_known_peak_trough():
    # peak=120 at t2, trough=90 at t3 → dd=30/120=0.25
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    assert abs(result.max_drawdown_pct - 0.25) < 0.001
    assert abs(result.max_drawdown_usd - 30.0) < 0.01


def test_current_drawdown_when_at_trough():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    assert abs(result.current_drawdown_pct - 0.25) < 0.001


def test_no_current_drawdown_at_peak():
    pairs = [("t1", 100.0), ("t2", 90.0), ("t3", 110.0)]
    result = compute_drawdown(pairs)
    assert result.current_drawdown_pct == 0.0


def test_drawdown_duration_tracked():
    # stays below peak for 2 bars
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 110.0), ("t4", 115.0), ("t5", 125.0)]
    result = compute_drawdown(pairs)
    assert result.drawdown_duration_bars >= 2


def test_summary_from_result():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    summary = summary_from_result(result)
    assert summary.max_drawdown_pct == result.max_drawdown_pct
    assert summary.max_drawdown_usd == Decimal(str(result.max_drawdown_usd))


def test_to_drawdown_report_curve_length():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    report = to_drawdown_report(result, "all")
    assert len(report.curve) == 3
    assert report.window == "all"
```

- [ ] **Step 2: Run — expect FAIL**

```
cd backend && pytest tests/test_portfolio_drawdown.py -v 2>&1 | head -10
```

- [ ] **Step 3: Create `drawdown.py`**

```python
# backend/app/portfolio/drawdown.py
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from app.schemas.portfolio import DrawdownPoint, DrawdownReport, DrawdownSummary


@dataclass
class DrawdownResult:
    max_drawdown_pct: float
    max_drawdown_usd: float
    current_drawdown_pct: float
    current_drawdown_usd: float
    drawdown_duration_bars: int
    curve: list[tuple[str, float, float]] = field(default_factory=list)


def compute_drawdown(equity_curve: list[tuple[str, float]]) -> DrawdownResult:
    if not equity_curve:
        return DrawdownResult(0.0, 0.0, 0.0, 0.0, 0)

    peak = equity_curve[0][1]
    max_dd_pct = 0.0
    max_dd_usd = 0.0
    max_duration = 0
    in_drawdown_since: Optional[int] = None
    curve_points: list[tuple[str, float, float]] = []

    for i, (ts, eq) in enumerate(equity_curve):
        if eq > peak:
            peak = eq
            in_drawdown_since = None

        dd_pct = (peak - eq) / peak if peak > 0 else 0.0
        dd_usd = peak - eq

        if dd_pct > 0:
            if in_drawdown_since is None:
                in_drawdown_since = i
            duration = i - in_drawdown_since + 1
            if duration > max_duration:
                max_duration = duration
        else:
            in_drawdown_since = None

        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct
            max_dd_usd = dd_usd

        curve_points.append((ts, round(dd_pct, 6), eq))

    last_eq = equity_curve[-1][1]
    current_peak = max(eq for _, eq in equity_curve)
    current_dd_pct = (current_peak - last_eq) / current_peak if current_peak > 0 else 0.0
    current_dd_usd = current_peak - last_eq

    return DrawdownResult(
        max_drawdown_pct=round(max_dd_pct, 6),
        max_drawdown_usd=round(max_dd_usd, 2),
        current_drawdown_pct=round(current_dd_pct, 6),
        current_drawdown_usd=round(current_dd_usd, 2),
        drawdown_duration_bars=max_duration,
        curve=curve_points,
    )


def summary_from_result(result: DrawdownResult) -> DrawdownSummary:
    return DrawdownSummary(
        max_drawdown_pct=result.max_drawdown_pct,
        max_drawdown_usd=Decimal(str(result.max_drawdown_usd)),
        current_drawdown_pct=result.current_drawdown_pct,
        current_drawdown_usd=Decimal(str(result.current_drawdown_usd)),
        drawdown_duration_bars=result.drawdown_duration_bars,
    )


def to_drawdown_report(result: DrawdownResult, window: str) -> DrawdownReport:
    return DrawdownReport(
        summary=summary_from_result(result),
        curve=[
            DrawdownPoint(
                timestamp=ts,
                drawdown_pct=round(dd_pct * 100, 4),
                equity=Decimal(str(eq)),
            )
            for ts, dd_pct, eq in result.curve
        ],
        window=window,
    )
```

- [ ] **Step 4: Run tests — expect PASS**

```
cd backend && pytest tests/test_portfolio_drawdown.py -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/portfolio/drawdown.py backend/tests/test_portfolio_drawdown.py
git commit -m "feat: drawdown tracker"
```

---

## Task 4: Trade Statistics Engine

**Files:**
- Create: `backend/app/portfolio/stats.py`
- Test: `backend/tests/test_trade_stats.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_trade_stats.py
from decimal import Decimal
from app.portfolio.stats import ClosedTradeData, compute_trade_stats


def _make(pnl: float, hours: float = 1.0) -> ClosedTradeData:
    return ClosedTradeData(realized_pnl=pnl, hold_duration_hours=hours)


def test_empty_returns_zeros():
    stats = compute_trade_stats([], "all")
    assert stats.total_trades == 0
    assert stats.win_rate == 0.0
    assert stats.avg_win_usd is None


def test_all_winners():
    trades = [_make(10.0), _make(20.0), _make(5.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.winning_trades == 3
    assert stats.losing_trades == 0
    assert stats.win_rate == 1.0
    assert stats.avg_win_usd == Decimal("11.67")


def test_all_losers():
    trades = [_make(-10.0), _make(-20.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.winning_trades == 0
    assert stats.win_rate == 0.0
    assert stats.avg_loss_usd == Decimal("-15.00")


def test_mixed_win_rate():
    trades = [_make(10.0), _make(-5.0), _make(8.0), _make(-3.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.win_rate == 0.5
    assert stats.total_trades == 4


def test_largest_win_and_loss():
    trades = [_make(50.0), _make(10.0), _make(-30.0), _make(-5.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.largest_win_usd == Decimal("50.00")
    assert stats.largest_loss_usd == Decimal("-30.00")


def test_max_consecutive_wins():
    trades = [_make(1.0), _make(2.0), _make(3.0), _make(-1.0), _make(1.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.max_consecutive_wins == 3
    assert stats.max_consecutive_losses == 1


def test_max_consecutive_losses():
    trades = [_make(-1.0), _make(-2.0), _make(5.0), _make(-1.0), _make(-2.0), _make(-3.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.max_consecutive_losses == 3


def test_avg_hold_duration():
    trades = [_make(10.0, 2.0), _make(-5.0, 4.0)]
    stats = compute_trade_stats(trades, "all")
    assert stats.avg_hold_duration_hours == 3.0


def test_window_stored():
    stats = compute_trade_stats([_make(10.0)], "weekly")
    assert stats.window == "weekly"
```

- [ ] **Step 2: Run — expect FAIL**

```
cd backend && pytest tests/test_trade_stats.py -v 2>&1 | head -10
```

- [ ] **Step 3: Create `stats.py`**

```python
# backend/app/portfolio/stats.py
from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Optional

from app.schemas.portfolio import TradeStatistics


@dataclass
class ClosedTradeData:
    realized_pnl: float
    hold_duration_hours: float


def _max_consecutive(trades: list[ClosedTradeData], condition: Callable[[ClosedTradeData], bool]) -> int:
    max_streak = current = 0
    for t in trades:
        if condition(t):
            current += 1
            if current > max_streak:
                max_streak = current
        else:
            current = 0
    return max_streak


def compute_trade_stats(trades: list[ClosedTradeData], window: str) -> TradeStatistics:
    if not trades:
        return TradeStatistics(
            total_trades=0, winning_trades=0, losing_trades=0,
            win_rate=0.0, avg_win_usd=None, avg_loss_usd=None,
            largest_win_usd=None, largest_loss_usd=None,
            max_consecutive_wins=0, max_consecutive_losses=0,
            avg_hold_duration_hours=None, window=window,
        )

    wins = [t for t in trades if t.realized_pnl > 0]
    losses = [t for t in trades if t.realized_pnl < 0]

    def _dec2(val: float) -> Decimal:
        return Decimal(str(round(val, 2)))

    return TradeStatistics(
        total_trades=len(trades),
        winning_trades=len(wins),
        losing_trades=len(losses),
        win_rate=round(len(wins) / len(trades), 4),
        avg_win_usd=_dec2(sum(t.realized_pnl for t in wins) / len(wins)) if wins else None,
        avg_loss_usd=_dec2(sum(t.realized_pnl for t in losses) / len(losses)) if losses else None,
        largest_win_usd=_dec2(max(t.realized_pnl for t in wins)) if wins else None,
        largest_loss_usd=_dec2(min(t.realized_pnl for t in losses)) if losses else None,
        max_consecutive_wins=_max_consecutive(trades, lambda t: t.realized_pnl > 0),
        max_consecutive_losses=_max_consecutive(trades, lambda t: t.realized_pnl < 0),
        avg_hold_duration_hours=round(sum(t.hold_duration_hours for t in trades) / len(trades), 2),
        window=window,
    )
```

- [ ] **Step 4: Run tests — expect PASS**

```
cd backend && pytest tests/test_trade_stats.py -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/portfolio/stats.py backend/tests/test_trade_stats.py
git commit -m "feat: trade statistics engine"
```

---

## Task 5: Portfolio Constraints

**Files:**
- Create: `backend/app/portfolio/constraints.py`
- Test: `backend/tests/test_portfolio_constraints.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_portfolio_constraints.py
from decimal import Decimal
from app.portfolio.constraints import (
    PortfolioConstraintInput, evaluate_constraints, get_sector,
    MAX_PORTFOLIO_RISK_PCT, MAX_SECTOR_EXPOSURE_PCT,
    MAX_STRATEGY_ALLOCATION_PCT, MAX_SYMBOL_ALLOCATION_PCT,
    CORRELATION_EXPOSURE_LIMIT,
)


def _make_input(**kwargs) -> PortfolioConstraintInput:
    defaults = dict(
        equity=Decimal("10000"),
        open_risk_amount=Decimal("0"),
        symbol_exposure={},
        strategy_allocation={},
        strategy_pnl_series={},
    )
    defaults.update(kwargs)
    return PortfolioConstraintInput(**defaults)


def test_no_violations_clean_portfolio():
    inp = _make_input()
    results = evaluate_constraints(inp)
    assert all(not v.breached for v in results)


def test_portfolio_risk_breach():
    inp = _make_input(open_risk_amount=Decimal("1500"))  # 15% > 10%
    results = evaluate_constraints(inp)
    risk_v = next(v for v in results if v.name == "max_portfolio_risk_pct")
    assert risk_v.breached


def test_portfolio_risk_within_limit():
    inp = _make_input(open_risk_amount=Decimal("500"))  # 5% < 10%
    results = evaluate_constraints(inp)
    risk_v = next(v for v in results if v.name == "max_portfolio_risk_pct")
    assert not risk_v.breached


def test_symbol_allocation_breach():
    inp = _make_input(symbol_exposure={"BTC/USDT": Decimal("4000")})  # 40% > 30%
    results = evaluate_constraints(inp)
    sym_v = next(v for v in results if "BTC/USDT" in v.name)
    assert sym_v.breached


def test_sector_exposure_breach():
    # BTC and ETH both → crypto_large_cap, combined 50% > 40%
    inp = _make_input(symbol_exposure={
        "BTC/USDT": Decimal("2500"),
        "ETH/USDT": Decimal("2500"),
    })
    results = evaluate_constraints(inp)
    sector_v = next(v for v in results if "crypto_large_cap" in v.name)
    assert sector_v.breached


def test_strategy_allocation_breach():
    inp = _make_input(strategy_allocation={"rsi_1": Decimal("6000")})  # 60% > 50%
    results = evaluate_constraints(inp)
    strat_v = next(v for v in results if "rsi_1" in v.name)
    assert strat_v.breached


def test_correlation_skipped_with_one_strategy():
    inp = _make_input(strategy_pnl_series={"s1": [1.0, 2.0, 3.0, 4.0, 5.0]})
    results = evaluate_constraints(inp)
    assert not any(v.name == "correlation_exposure" for v in results)


def test_correlation_breach():
    # Two strategies with identical PnL → correlation=1.0 > 0.70
    series = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    inp = _make_input(strategy_pnl_series={"s1": series, "s2": series})
    results = evaluate_constraints(inp)
    corr_v = next((v for v in results if v.name == "correlation_exposure"), None)
    assert corr_v is not None
    assert corr_v.breached


def test_get_sector_known():
    assert get_sector("BTC/USDT") == "crypto_large_cap"
    assert get_sector("BNB/USDT") == "exchange_tokens"
    assert get_sector("SOL/USDT") == "crypto_alt_l1"


def test_get_sector_unknown_returns_misc():
    assert get_sector("DOGE/USDT") == "crypto_misc"
```

- [ ] **Step 2: Run — expect FAIL**

```
cd backend && pytest tests/test_portfolio_constraints.py -v 2>&1 | head -10
```

- [ ] **Step 3: Create `constraints.py`**

```python
# backend/app/portfolio/constraints.py
from dataclasses import dataclass
from decimal import Decimal

from app.schemas.portfolio import ConstraintViolation

MAX_PORTFOLIO_RISK_PCT = 0.10
MAX_SECTOR_EXPOSURE_PCT = 0.40
MAX_STRATEGY_ALLOCATION_PCT = 0.50
MAX_SYMBOL_ALLOCATION_PCT = 0.30
CORRELATION_EXPOSURE_LIMIT = 0.70

SECTOR_MAP: dict[str, str] = {
    "BTC/USDT": "crypto_large_cap", "BTC/USD": "crypto_large_cap",
    "ETH/USDT": "crypto_large_cap", "ETH/USD": "crypto_large_cap",
    "BNB/USDT": "exchange_tokens",  "BNB/USD": "exchange_tokens",
    "SOL/USDT": "crypto_alt_l1",   "SOL/USD": "crypto_alt_l1",
    "AVAX/USDT": "crypto_alt_l1",
    "ADA/USDT": "crypto_alt", "XRP/USDT": "crypto_alt",
    "DOT/USDT": "crypto_alt", "MATIC/USDT": "crypto_alt",
}


def get_sector(symbol: str) -> str:
    return SECTOR_MAP.get(symbol, "crypto_misc")


@dataclass
class PortfolioConstraintInput:
    equity: Decimal
    open_risk_amount: Decimal
    symbol_exposure: dict[str, Decimal]
    strategy_allocation: dict[str, Decimal]
    strategy_pnl_series: dict[str, list[float]]


def evaluate_constraints(data: PortfolioConstraintInput) -> list[ConstraintViolation]:
    violations: list[ConstraintViolation] = []
    safe_equity = float(data.equity) if data.equity > 0 else 1.0

    portfolio_risk_pct = float(data.open_risk_amount) / safe_equity
    violations.append(ConstraintViolation(
        name="max_portfolio_risk_pct",
        current_value=round(portfolio_risk_pct, 4),
        limit=MAX_PORTFOLIO_RISK_PCT,
        breached=portfolio_risk_pct > MAX_PORTFOLIO_RISK_PCT,
        description=f"Open risk {portfolio_risk_pct:.1%} vs limit {MAX_PORTFOLIO_RISK_PCT:.0%}",
    ))

    for symbol, val in data.symbol_exposure.items():
        sym_pct = float(val) / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_symbol_allocation_{symbol}",
            current_value=round(sym_pct, 4),
            limit=MAX_SYMBOL_ALLOCATION_PCT,
            breached=sym_pct > MAX_SYMBOL_ALLOCATION_PCT,
            description=f"{symbol} {sym_pct:.1%} vs limit {MAX_SYMBOL_ALLOCATION_PCT:.0%}",
        ))

    sector_totals: dict[str, float] = {}
    for symbol, val in data.symbol_exposure.items():
        sector = get_sector(symbol)
        sector_totals[sector] = sector_totals.get(sector, 0.0) + float(val)
    for sector, total in sector_totals.items():
        sector_pct = total / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_sector_exposure_{sector}",
            current_value=round(sector_pct, 4),
            limit=MAX_SECTOR_EXPOSURE_PCT,
            breached=sector_pct > MAX_SECTOR_EXPOSURE_PCT,
            description=f"{sector} {sector_pct:.1%} vs limit {MAX_SECTOR_EXPOSURE_PCT:.0%}",
        ))

    for strategy_id, val in data.strategy_allocation.items():
        strat_pct = float(val) / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_strategy_allocation_{strategy_id}",
            current_value=round(strat_pct, 4),
            limit=MAX_STRATEGY_ALLOCATION_PCT,
            breached=strat_pct > MAX_STRATEGY_ALLOCATION_PCT,
            description=f"Strategy {strategy_id} {strat_pct:.1%} vs limit {MAX_STRATEGY_ALLOCATION_PCT:.0%}",
        ))

    series = {sid: s for sid, s in data.strategy_pnl_series.items() if len(s) >= 5}
    if len(series) >= 2:
        corr = _avg_pairwise_correlation(list(series.values()))
        violations.append(ConstraintViolation(
            name="correlation_exposure",
            current_value=round(corr, 4),
            limit=CORRELATION_EXPOSURE_LIMIT,
            breached=corr > CORRELATION_EXPOSURE_LIMIT,
            description=f"Avg strategy correlation {corr:.2f} vs limit {CORRELATION_EXPOSURE_LIMIT:.2f}",
        ))

    return violations


def _avg_pairwise_correlation(series: list[list[float]]) -> float:
    n = len(series)
    total, count = 0.0, 0
    for i in range(n):
        for j in range(i + 1, n):
            c = _pearson(series[i], series[j])
            if c is not None:
                total += abs(c)
                count += 1
    return total / count if count > 0 else 0.0


def _pearson(a: list[float], b: list[float]) -> float | None:
    length = min(len(a), len(b))
    if length < 2:
        return None
    a_t, b_t = a[-length:], b[-length:]
    mean_a = sum(a_t) / length
    mean_b = sum(b_t) / length
    num = sum((a_t[i] - mean_a) * (b_t[i] - mean_b) for i in range(length))
    den_a = sum((x - mean_a) ** 2 for x in a_t) ** 0.5
    den_b = sum((x - mean_b) ** 2 for x in b_t) ** 0.5
    if den_a == 0 or den_b == 0:
        return None
    return num / (den_a * den_b)
```

- [ ] **Step 4: Run tests — expect PASS**

```
cd backend && pytest tests/test_portfolio_constraints.py -v
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/portfolio/constraints.py backend/tests/test_portfolio_constraints.py
git commit -m "feat: portfolio constraint evaluator"
```

---

## Task 6: Capital Allocation Engine

**Files:**
- Create: `backend/app/portfolio/allocation.py`

- [ ] **Step 1: Create `allocation.py`**

```python
# backend/app/portfolio/allocation.py
from dataclasses import dataclass
from decimal import Decimal

from app.schemas.portfolio import StrategyAllocation


@dataclass
class AllocationInput:
    strategy_id: str
    strategy_name: str
    position_value: Decimal
    open_risk: Decimal
    open_trade_count: int


def compute_allocation(
    inputs: list[AllocationInput],
    equity: Decimal,
) -> list[StrategyAllocation]:
    safe_equity = float(equity) if equity > 0 else 1.0
    result = [
        StrategyAllocation(
            strategy_id=inp.strategy_id,
            strategy_name=inp.strategy_name,
            position_value=inp.position_value,
            open_risk=inp.open_risk,
            pct_of_equity=round(float(inp.position_value) / safe_equity, 4),
            open_trade_count=inp.open_trade_count,
        )
        for inp in inputs
    ]
    return sorted(result, key=lambda x: x.position_value, reverse=True)
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/portfolio/allocation.py
git commit -m "feat: capital allocation engine"
```

---

## Task 7: Portfolio Manager

**Files:**
- Create: `backend/app/portfolio/manager.py`

- [ ] **Step 1: Create `manager.py`**

```python
# backend/app/portfolio/manager.py
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.engine.account import get_balance
from app.models.position import Position
from app.models.trade import Trade
from app.portfolio import analytics, constraints, drawdown, stats
from app.portfolio.allocation import AllocationInput, compute_allocation
from app.portfolio.constraints import PortfolioConstraintInput
from app.portfolio.drawdown import summary_from_result, to_drawdown_report
from app.portfolio.stats import ClosedTradeData, compute_trade_stats
from app.portfolio.time_windows import TimeWindow, window_cutoff
from app.schemas.portfolio import (
    DrawdownReport,
    ExposureReport,
    PerformanceAnalytics,
    PortfolioOverview,
    SectorExposure,
    StrategyAllocation,
    StrategyComparison,
    StrategyExposure,
    SymbolExposure,
    TradeStatistics,
)


class PortfolioManager:

    async def _load_closed_trades(self, cutoff: datetime) -> list[Trade]:
        async with SessionLocal() as db:
            return list((await db.scalars(
                select(Trade).where(
                    Trade.mode == settings.MODE,
                    Trade.status == "closed",
                    Trade.closed_at.isnot(None),
                    Trade.closed_at >= cutoff,
                ).order_by(Trade.closed_at)
            )).all())

    async def _load_open_trades(self) -> list[Trade]:
        async with SessionLocal() as db:
            return list((await db.scalars(
                select(Trade).where(Trade.mode == settings.MODE, Trade.status == "open")
            )).all())

    async def _load_positions(self) -> list[Position]:
        async with SessionLocal() as db:
            return list((await db.scalars(
                select(Position).where(Position.mode == settings.MODE)
            )).all())

    def _build_equity_curve(
        self, closed_trades: list[Trade], equity: Decimal
    ) -> tuple[list[float], list[tuple[str, float]], list[float]]:
        realized = sum((t.realized_pnl or Decimal("0") for t in closed_trades), Decimal("0"))
        initial = float(equity) - float(realized)
        pnl_values: list[float] = []
        eq_pairs: list[tuple[str, float]] = []
        running = initial
        for t in closed_trades:
            p = float(t.realized_pnl or 0)
            pnl_values.append(p)
            running += p
            if t.closed_at:
                eq_pairs.append((t.closed_at.isoformat(), running))
        eq_curve = [initial] + [eq for _, eq in eq_pairs] + [float(equity)]
        return eq_curve, eq_pairs, pnl_values

    def _days_elapsed(self, closed_trades: list[Trade]) -> float:
        if not closed_trades or not closed_trades[0].closed_at:
            return 1.0
        delta = datetime.now(timezone.utc) - closed_trades[0].closed_at
        return max(1.0, delta.total_seconds() / 86400)

    def _build_allocation(
        self, positions: list[Position], open_trades: list[Trade], equity: Decimal
    ) -> list[StrategyAllocation]:
        strategy_map: dict[str, AllocationInput] = {}
        sym_to_strategy: dict[str, str] = {}
        for t in open_trades:
            sid = str(t.strategy_id) if t.strategy_id else "_unassigned"
            sym_to_strategy[t.symbol] = sid
            if sid not in strategy_map:
                strategy_map[sid] = AllocationInput(
                    strategy_id=sid, strategy_name=sid,
                    position_value=Decimal("0"), open_risk=Decimal("0"),
                    open_trade_count=0,
                )
            strategy_map[sid].open_trade_count += 1
            if t.stop_loss:
                strategy_map[sid].open_risk += abs(t.entry_price - t.stop_loss) * t.quantity

        for pos in positions:
            sid = sym_to_strategy.get(pos.symbol, "_unassigned")
            if sid not in strategy_map:
                strategy_map[sid] = AllocationInput(
                    strategy_id=sid, strategy_name=sid,
                    position_value=Decimal("0"), open_risk=Decimal("0"),
                    open_trade_count=0,
                )
            strategy_map[sid].position_value += pos.quantity * pos.current_price

        return compute_allocation(list(strategy_map.values()), equity)

    async def get_overview(self, window: TimeWindow = TimeWindow.ALL) -> PortfolioOverview:
        cutoff = window_cutoff(window)
        closed_trades = await self._load_closed_trades(cutoff)
        open_trades = await self._load_open_trades()
        positions = await self._load_positions()
        balance = await get_balance()

        unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
        equity = balance + unrealized

        eq_curve, eq_pairs, pnl_values = self._build_equity_curve(closed_trades, equity)
        days = self._days_elapsed(closed_trades)

        perf = analytics.compute_performance(eq_curve, pnl_values, days, window.value)
        dd_result = drawdown.compute_drawdown(eq_pairs)
        dd_summary = summary_from_result(dd_result)

        trade_data = [
            ClosedTradeData(
                realized_pnl=float(t.realized_pnl or 0),
                hold_duration_hours=(
                    (t.closed_at - t.opened_at).total_seconds() / 3600
                    if t.closed_at and t.opened_at else 0.0
                ),
            )
            for t in closed_trades
        ]
        trade_stats = compute_trade_stats(trade_data, window.value)
        alloc = self._build_allocation(positions, open_trades, equity)

        symbol_exposure: dict[str, Decimal] = {}
        for pos in positions:
            val = pos.quantity * pos.current_price
            symbol_exposure[pos.symbol] = symbol_exposure.get(pos.symbol, Decimal("0")) + val

        strategy_pnl: dict[str, list[float]] = {}
        for t in closed_trades:
            sid = str(t.strategy_id) if t.strategy_id else "_unassigned"
            strategy_pnl.setdefault(sid, []).append(float(t.realized_pnl or 0))

        open_risk = sum((a.open_risk for a in alloc), Decimal("0"))
        constraint_violations = constraints.evaluate_constraints(PortfolioConstraintInput(
            equity=equity,
            open_risk_amount=open_risk,
            symbol_exposure=symbol_exposure,
            strategy_allocation={a.strategy_id: a.position_value for a in alloc},
            strategy_pnl_series=strategy_pnl,
        ))

        realized_total = sum((t.realized_pnl or Decimal("0") for t in closed_trades), Decimal("0"))
        return PortfolioOverview(
            equity=equity,
            account_balance=balance,
            unrealized_pnl=unrealized,
            realized_pnl=realized_total,
            total_pnl=realized_total + unrealized,
            open_position_count=len(positions),
            total_trade_count=len(closed_trades),
            performance=perf,
            drawdown=dd_summary,
            stats=trade_stats,
            allocation=alloc,
            constraint_violations=constraint_violations,
            window=window.value,
            computed_at=datetime.now(timezone.utc),
        )

    async def get_drawdown_report(self, window: TimeWindow = TimeWindow.ALL) -> DrawdownReport:
        cutoff = window_cutoff(window)
        closed_trades = await self._load_closed_trades(cutoff)
        positions = await self._load_positions()
        balance = await get_balance()
        unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
        equity = balance + unrealized
        _, eq_pairs, _ = self._build_equity_curve(closed_trades, equity)
        result = drawdown.compute_drawdown(eq_pairs)
        return to_drawdown_report(result, window.value)

    async def get_analytics(self, window: TimeWindow = TimeWindow.ALL) -> PerformanceAnalytics:
        cutoff = window_cutoff(window)
        closed_trades = await self._load_closed_trades(cutoff)
        positions = await self._load_positions()
        balance = await get_balance()
        unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
        equity = balance + unrealized
        eq_curve, _, pnl_values = self._build_equity_curve(closed_trades, equity)
        days = self._days_elapsed(closed_trades)
        return analytics.compute_performance(eq_curve, pnl_values, days, window.value)

    async def get_stats(self, window: TimeWindow = TimeWindow.ALL) -> TradeStatistics:
        cutoff = window_cutoff(window)
        closed_trades = await self._load_closed_trades(cutoff)
        trade_data = [
            ClosedTradeData(
                realized_pnl=float(t.realized_pnl or 0),
                hold_duration_hours=(
                    (t.closed_at - t.opened_at).total_seconds() / 3600
                    if t.closed_at and t.opened_at else 0.0
                ),
            )
            for t in closed_trades
        ]
        return compute_trade_stats(trade_data, window.value)

    async def get_allocation(self) -> list[StrategyAllocation]:
        open_trades = await self._load_open_trades()
        positions = await self._load_positions()
        balance = await get_balance()
        unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
        equity = balance + unrealized
        return self._build_allocation(positions, open_trades, equity)

    async def get_strategy_comparison(
        self, window: TimeWindow = TimeWindow.ALL
    ) -> list[StrategyComparison]:
        cutoff = window_cutoff(window)
        closed_trades = await self._load_closed_trades(cutoff)
        by_strategy: dict[str, list[Trade]] = {}
        for t in closed_trades:
            sid = str(t.strategy_id) if t.strategy_id else "_unassigned"
            by_strategy.setdefault(sid, []).append(t)

        comparisons: list[StrategyComparison] = []
        for sid, trades in by_strategy.items():
            pnl_values = [float(t.realized_pnl or 0) for t in trades]
            wins = [p for p in pnl_values if p > 0]
            wr = len(wins) / len(pnl_values) if pnl_values else 0.0
            eq = [0.0]
            running = 0.0
            for p in pnl_values:
                running += p
                eq.append(running)
            _exp = analytics.expectancy(pnl_values)
            comparisons.append(StrategyComparison(
                strategy_id=sid,
                strategy_name=sid,
                total_trades=len(trades),
                win_rate=round(wr, 4),
                total_pnl=Decimal(str(round(sum(pnl_values), 2))),
                sharpe_ratio=analytics.sharpe_ratio(eq),
                profit_factor=analytics.profit_factor(pnl_values),
                max_drawdown_pct=analytics.max_drawdown_pct(eq),
                expectancy=Decimal(str(_exp)) if _exp is not None else None,
                window=window.value,
            ))
        return sorted(comparisons, key=lambda x: x.total_pnl, reverse=True)

    async def get_exposure_report(self) -> ExposureReport:
        positions = await self._load_positions()
        open_trades = await self._load_open_trades()
        balance = await get_balance()
        unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
        equity = balance + unrealized
        safe_equity = float(equity) if equity > 0 else 1.0

        symbol_map: dict[str, Decimal] = {}
        for pos in positions:
            val = pos.quantity * pos.current_price
            symbol_map[pos.symbol] = symbol_map.get(pos.symbol, Decimal("0")) + val

        by_symbol = [
            SymbolExposure(
                symbol=sym, value=val,
                pct_of_equity=round(float(val) / safe_equity, 4),
                sector=constraints.get_sector(sym),
            )
            for sym, val in sorted(symbol_map.items(), key=lambda x: x[1], reverse=True)
        ]

        strat_map: dict[str, Decimal] = {}
        for t in open_trades:
            sid = str(t.strategy_id) if t.strategy_id else "_unassigned"
            strat_map[sid] = strat_map.get(sid, Decimal("0")) + symbol_map.get(t.symbol, Decimal("0"))

        by_strategy = [
            StrategyExposure(
                strategy_id=sid, value=val,
                pct_of_equity=round(float(val) / safe_equity, 4),
            )
            for sid, val in sorted(strat_map.items(), key=lambda x: x[1], reverse=True)
        ]

        sector_map: dict[str, Decimal] = {}
        for sym, val in symbol_map.items():
            sector = constraints.get_sector(sym)
            sector_map[sector] = sector_map.get(sector, Decimal("0")) + val

        by_sector = [
            SectorExposure(
                sector=s, value=v,
                pct_of_equity=round(float(v) / safe_equity, 4),
            )
            for s, v in sorted(sector_map.items(), key=lambda x: x[1], reverse=True)
        ]

        open_risk = sum(
            abs(t.entry_price - t.stop_loss) * t.quantity
            for t in open_trades if t.stop_loss
        , Decimal("0"))

        violations = constraints.evaluate_constraints(PortfolioConstraintInput(
            equity=equity,
            open_risk_amount=open_risk,
            symbol_exposure=symbol_map,
            strategy_allocation={sid: v for sid, v in strat_map.items()},
            strategy_pnl_series={},
        ))

        return ExposureReport(
            by_symbol=by_symbol,
            by_strategy=by_strategy,
            by_sector=by_sector,
            constraint_violations=violations,
        )


portfolio_manager = PortfolioManager()
```

- [ ] **Step 2: Commit**

```bash
git add backend/app/portfolio/manager.py
git commit -m "feat: portfolio manager"
```

---

## Task 8: Portfolio API Router + Tests

**Files:**
- Create: `backend/app/api/portfolio.py`
- Modify: `backend/app/api/router.py`
- Test: `backend/tests/test_portfolio_api.py`

- [ ] **Step 1: Write the failing tests**

```python
# backend/tests/test_portfolio_api.py
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.portfolio.time_windows import TimeWindow
from app.schemas.portfolio import (
    DrawdownReport, DrawdownSummary, ExposureReport,
    PerformanceAnalytics, PortfolioOverview, DrawdownSummary,
    TradeStatistics, StrategyComparison,
)


def _empty_overview(window: str = "all") -> PortfolioOverview:
    perf = PerformanceAnalytics(window=window)
    dd = DrawdownSummary(
        max_drawdown_pct=0.0, max_drawdown_usd=Decimal("0"),
        current_drawdown_pct=0.0, current_drawdown_usd=Decimal("0"),
        drawdown_duration_bars=0,
    )
    stats = TradeStatistics(
        total_trades=0, winning_trades=0, losing_trades=0,
        win_rate=0.0, max_consecutive_wins=0, max_consecutive_losses=0,
        window=window,
    )
    return PortfolioOverview(
        equity=Decimal("10000"), account_balance=Decimal("10000"),
        unrealized_pnl=Decimal("0"), realized_pnl=Decimal("0"),
        total_pnl=Decimal("0"), open_position_count=0, total_trade_count=0,
        performance=perf, drawdown=dd, stats=stats, allocation=[],
        constraint_violations=[], window=window,
        computed_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def client():
    return TestClient(app)


@patch("app.api.portfolio.portfolio_manager")
def test_overview_200(mock_mgr, client):
    mock_mgr.get_overview = AsyncMock(return_value=_empty_overview())
    r = client.get("/api/portfolio/overview")
    assert r.status_code == 200
    data = r.json()
    assert "equity" in data
    assert "performance" in data
    assert "drawdown" in data


@patch("app.api.portfolio.portfolio_manager")
def test_analytics_200(mock_mgr, client):
    mock_mgr.get_analytics = AsyncMock(return_value=PerformanceAnalytics(window="all"))
    r = client.get("/api/portfolio/analytics")
    assert r.status_code == 200
    data = r.json()
    assert "sharpe_ratio" in data


@patch("app.api.portfolio.portfolio_manager")
def test_drawdown_200(mock_mgr, client):
    dd_summary = DrawdownSummary(
        max_drawdown_pct=0.0, max_drawdown_usd=Decimal("0"),
        current_drawdown_pct=0.0, current_drawdown_usd=Decimal("0"),
        drawdown_duration_bars=0,
    )
    mock_mgr.get_drawdown_report = AsyncMock(
        return_value=DrawdownReport(summary=dd_summary, curve=[], window="all")
    )
    r = client.get("/api/portfolio/drawdown")
    assert r.status_code == 200
    assert "summary" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_allocation_200(mock_mgr, client):
    mock_mgr.get_allocation = AsyncMock(return_value=[])
    r = client.get("/api/portfolio/allocation")
    assert r.status_code == 200
    assert r.json() == []


@patch("app.api.portfolio.portfolio_manager")
def test_strategy_comparison_200(mock_mgr, client):
    mock_mgr.get_strategy_comparison = AsyncMock(return_value=[])
    r = client.get("/api/portfolio/strategies/comparison")
    assert r.status_code == 200
    assert r.json() == []


@patch("app.api.portfolio.portfolio_manager")
def test_stats_200(mock_mgr, client):
    stats = TradeStatistics(
        total_trades=0, winning_trades=0, losing_trades=0,
        win_rate=0.0, max_consecutive_wins=0, max_consecutive_losses=0,
        window="all",
    )
    mock_mgr.get_stats = AsyncMock(return_value=stats)
    r = client.get("/api/portfolio/stats")
    assert r.status_code == 200
    assert "total_trades" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_exposure_200(mock_mgr, client):
    mock_mgr.get_exposure_report = AsyncMock(
        return_value=ExposureReport(by_symbol=[], by_strategy=[], by_sector=[], constraint_violations=[])
    )
    r = client.get("/api/portfolio/exposure")
    assert r.status_code == 200
    assert "by_symbol" in r.json()


@patch("app.api.portfolio.portfolio_manager")
def test_window_param_passed(mock_mgr, client):
    mock_mgr.get_analytics = AsyncMock(return_value=PerformanceAnalytics(window="weekly"))
    r = client.get("/api/portfolio/analytics?window=weekly")
    assert r.status_code == 200
    mock_mgr.get_analytics.assert_called_once_with(TimeWindow.WEEKLY)
```

- [ ] **Step 2: Run — expect FAIL**

```
cd backend && pytest tests/test_portfolio_api.py -v 2>&1 | head -20
```

- [ ] **Step 3: Create `api/portfolio.py`**

```python
# backend/app/api/portfolio.py
from fastapi import APIRouter, Query

from app.portfolio.manager import portfolio_manager
from app.portfolio.time_windows import TimeWindow
from app.schemas.portfolio import (
    DrawdownReport,
    ExposureReport,
    PerformanceAnalytics,
    PortfolioOverview,
    StrategyAllocation,
    StrategyComparison,
    TradeStatistics,
)

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/overview", response_model=PortfolioOverview)
async def get_overview(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> PortfolioOverview:
    return await portfolio_manager.get_overview(window)


@router.get("/analytics", response_model=PerformanceAnalytics)
async def get_analytics(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> PerformanceAnalytics:
    return await portfolio_manager.get_analytics(window)


@router.get("/drawdown", response_model=DrawdownReport)
async def get_drawdown(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> DrawdownReport:
    return await portfolio_manager.get_drawdown_report(window)


@router.get("/allocation", response_model=list[StrategyAllocation])
async def get_allocation() -> list[StrategyAllocation]:
    return await portfolio_manager.get_allocation()


@router.get("/strategies/comparison", response_model=list[StrategyComparison])
async def get_strategy_comparison(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> list[StrategyComparison]:
    return await portfolio_manager.get_strategy_comparison(window)


@router.get("/stats", response_model=TradeStatistics)
async def get_stats(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> TradeStatistics:
    return await portfolio_manager.get_stats(window)


@router.get("/exposure", response_model=ExposureReport)
async def get_exposure() -> ExposureReport:
    return await portfolio_manager.get_exposure_report()
```

- [ ] **Step 4: Register in `router.py`**

Edit `backend/app/api/router.py` — add these two lines:

```python
from app.api.portfolio import router as portfolio_router
```

and:

```python
api_router.include_router(portfolio_router)
```

Full file after edit:

```python
# backend/app/api/router.py
from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.health import router as health_router
from app.api.integrations import router as integrations_router
from app.api.pnl import router as pnl_router
from app.api.portfolio import router as portfolio_router
from app.api.positions import router as positions_router
from app.api.risk import router as risk_router
from app.api.strategies import router as strategies_router
from app.api.trades import router as trades_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(trades_router)
api_router.include_router(positions_router)
api_router.include_router(pnl_router)
api_router.include_router(portfolio_router)
api_router.include_router(strategies_router)
api_router.include_router(risk_router)
api_router.include_router(ai_router)
api_router.include_router(integrations_router)
```

- [ ] **Step 5: Run tests — expect PASS**

```
cd backend && pytest tests/test_portfolio_api.py -v
```

- [ ] **Step 6: Run full test suite — no regressions**

```
cd backend && pytest -v 2>&1 | tail -20
```

Expected: all existing tests still pass.

- [ ] **Step 7: Commit**

```bash
git add backend/app/api/portfolio.py backend/app/api/router.py backend/tests/test_portfolio_api.py
git commit -m "feat: portfolio API router"
```

---

## Task 9: Frontend API Types + Client Methods

**Files:**
- Modify: `frontend/src/lib/api.ts`

- [ ] **Step 1: Add portfolio types and `api.portfolio` namespace to `api.ts`**

Add this block **before** the `export const api = {` line:

```typescript
// ── Portfolio ──────────────────────────────────────────────────────────────

export type TimeWindow = 'daily' | 'weekly' | 'monthly' | 'all'

export interface PerformanceAnalytics {
  sharpe_ratio: number | null
  sortino_ratio: number | null
  calmar_ratio: number | null
  profit_factor: number | null
  expectancy: string | null
  max_drawdown_pct: number
  recovery_factor: number | null
  cagr: number | null
  window: string
}

export interface DrawdownSummary {
  max_drawdown_pct: number
  max_drawdown_usd: string
  current_drawdown_pct: number
  current_drawdown_usd: string
  drawdown_duration_bars: number
}

export interface DrawdownPoint {
  timestamp: string
  drawdown_pct: number
  equity: string
}

export interface DrawdownReport {
  summary: DrawdownSummary
  curve: DrawdownPoint[]
  window: string
}

export interface TradeStatistics {
  total_trades: number
  winning_trades: number
  losing_trades: number
  win_rate: number
  avg_win_usd: string | null
  avg_loss_usd: string | null
  largest_win_usd: string | null
  largest_loss_usd: string | null
  max_consecutive_wins: number
  max_consecutive_losses: number
  avg_hold_duration_hours: number | null
  window: string
}

export interface StrategyAllocation {
  strategy_id: string
  strategy_name: string
  position_value: string
  open_risk: string
  pct_of_equity: number
  open_trade_count: number
}

export interface StrategyComparison {
  strategy_id: string
  strategy_name: string
  total_trades: number
  win_rate: number
  total_pnl: string
  sharpe_ratio: number | null
  profit_factor: number | null
  max_drawdown_pct: number
  expectancy: string | null
  window: string
}

export interface ConstraintViolation {
  name: string
  current_value: number
  limit: number
  breached: boolean
  description: string
}

export interface SymbolExposure {
  symbol: string
  value: string
  pct_of_equity: number
  sector: string
}

export interface StrategyExposure {
  strategy_id: string
  value: string
  pct_of_equity: number
}

export interface SectorExposure {
  sector: string
  value: string
  pct_of_equity: number
}

export interface ExposureReport {
  by_symbol: SymbolExposure[]
  by_strategy: StrategyExposure[]
  by_sector: SectorExposure[]
  constraint_violations: ConstraintViolation[]
}

export interface PortfolioOverview {
  equity: string
  account_balance: string
  unrealized_pnl: string
  realized_pnl: string
  total_pnl: string
  open_position_count: number
  total_trade_count: number
  performance: PerformanceAnalytics
  drawdown: DrawdownSummary
  stats: TradeStatistics
  allocation: StrategyAllocation[]
  constraint_violations: ConstraintViolation[]
  window: string
  computed_at: string
}
```

Add `portfolio` namespace inside `export const api = { ... }` (after the `integrations` block):

```typescript
  portfolio: {
    overview: (window: TimeWindow = 'all') =>
      request<PortfolioOverview>(`/portfolio/overview?window=${window}`),
    analytics: (window: TimeWindow = 'all') =>
      request<PerformanceAnalytics>(`/portfolio/analytics?window=${window}`),
    drawdown: (window: TimeWindow = 'all') =>
      request<DrawdownReport>(`/portfolio/drawdown?window=${window}`),
    allocation: () =>
      request<StrategyAllocation[]>('/portfolio/allocation'),
    strategyComparison: (window: TimeWindow = 'all') =>
      request<StrategyComparison[]>(`/portfolio/strategies/comparison?window=${window}`),
    stats: (window: TimeWindow = 'all') =>
      request<TradeStatistics>(`/portfolio/stats?window=${window}`),
    exposure: () =>
      request<ExposureReport>('/portfolio/exposure'),
  },
```

- [ ] **Step 2: Typecheck**

```
cd frontend && npm run typecheck
```

Expected: no errors

- [ ] **Step 3: Commit**

```bash
git add frontend/src/lib/api.ts
git commit -m "feat: portfolio API client types"
```

---

## Task 10: Frontend Hooks

**Files:** 7 new hook files in `frontend/src/hooks/`

- [ ] **Step 1: Create all 7 hooks**

```typescript
// frontend/src/hooks/usePortfolioOverview.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type PortfolioOverview, type TimeWindow } from '@/lib/api'

interface Result {
  data: PortfolioOverview | null
  loading: boolean
  error: string | null
  refetch: () => void
}

export function usePortfolioOverview(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<PortfolioOverview | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.overview(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load portfolio')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error, refetch: fetch }
}
```

```typescript
// frontend/src/hooks/usePortfolioAnalytics.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type PerformanceAnalytics, type TimeWindow } from '@/lib/api'

interface Result {
  data: PerformanceAnalytics | null
  loading: boolean
  error: string | null
}

export function usePortfolioAnalytics(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<PerformanceAnalytics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.analytics(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

```typescript
// frontend/src/hooks/useDrawdown.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type DrawdownReport, type TimeWindow } from '@/lib/api'

interface Result {
  data: DrawdownReport | null
  loading: boolean
  error: string | null
}

export function useDrawdown(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<DrawdownReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.drawdown(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load drawdown')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

```typescript
// frontend/src/hooks/usePortfolioAllocation.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type StrategyAllocation } from '@/lib/api'

interface Result {
  data: StrategyAllocation[]
  loading: boolean
  error: string | null
}

export function usePortfolioAllocation(intervalMs = 30_000): Result {
  const [data, setData] = useState<StrategyAllocation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.allocation())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load allocation')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

```typescript
// frontend/src/hooks/useStrategyComparison.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type StrategyComparison, type TimeWindow } from '@/lib/api'

interface Result {
  data: StrategyComparison[]
  loading: boolean
  error: string | null
}

export function useStrategyComparison(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<StrategyComparison[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.strategyComparison(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load comparison')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

```typescript
// frontend/src/hooks/usePortfolioStats.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type TradeStatistics, type TimeWindow } from '@/lib/api'

interface Result {
  data: TradeStatistics | null
  loading: boolean
  error: string | null
}

export function usePortfolioStats(window: TimeWindow = 'all', intervalMs = 30_000): Result {
  const [data, setData] = useState<TradeStatistics | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.stats(window))
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load stats')
    } finally {
      setLoading(false)
    }
  }, [window])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

```typescript
// frontend/src/hooks/useExposureData.ts
import { useCallback, useEffect, useState } from 'react'
import { api, type ExposureReport } from '@/lib/api'

interface Result {
  data: ExposureReport | null
  loading: boolean
  error: string | null
}

export function useExposureData(intervalMs = 30_000): Result {
  const [data, setData] = useState<ExposureReport | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetch = useCallback(async () => {
    try {
      setData(await api.portfolio.exposure())
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load exposure')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void fetch()
    const id = setInterval(() => void fetch(), intervalMs)
    return () => clearInterval(id)
  }, [fetch, intervalMs])

  return { data, loading, error }
}
```

- [ ] **Step 2: Typecheck**

```
cd frontend && npm run typecheck
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/hooks/usePortfolioOverview.ts frontend/src/hooks/usePortfolioAnalytics.ts \
  frontend/src/hooks/useDrawdown.ts frontend/src/hooks/usePortfolioAllocation.ts \
  frontend/src/hooks/useStrategyComparison.ts frontend/src/hooks/usePortfolioStats.ts \
  frontend/src/hooks/useExposureData.ts
git commit -m "feat: portfolio hooks"
```

---

## Task 11: Frontend Components

**Files:** 6 new component files

- [ ] **Step 1: Create `PortfolioOverviewPanel.tsx`**

```tsx
// frontend/src/components/PortfolioOverviewPanel.tsx
import { BarChart2, DollarSign, TrendingDown, TrendingUp } from 'lucide-react'
import { KPICard } from '@/components/KPICard'
import type { PortfolioOverview, TimeWindow } from '@/lib/api'

interface Props {
  data: PortfolioOverview | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

function fmt$(v: string | undefined) {
  if (!v) return '—'
  const n = parseFloat(v)
  return '$' + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

function fmtPct(v: number | null | undefined) {
  if (v == null) return '—'
  return (v * 100).toFixed(2) + '%'
}

function fmtPnL(v: string | undefined) {
  if (!v) return '—'
  const n = parseFloat(v)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
}

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

export function PortfolioOverviewPanel({ data, loading, window, onWindowChange }: Props) {
  const violations = data?.constraint_violations.filter((v) => v.breached) ?? []

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Portfolio Overview</span>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {violations.length > 0 && (
        <div className="mb-4 space-y-1">
          {violations.map((v) => (
            <div key={v.name} className="flex items-center gap-2 px-3 py-1.5 rounded bg-accent-red/10 border border-accent-red/20">
              <span className="font-mono text-[10px] text-accent-red">{v.description}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <KPICard
          label="Equity"
          value={loading && !data ? '—' : fmt$(data?.equity)}
          sub={data ? `balance ${fmt$(data.account_balance)}` : undefined}
          trend="neutral"
          icon={DollarSign}
        />
        <KPICard
          label="Realized P&L"
          value={loading && !data ? '—' : fmtPnL(data?.realized_pnl)}
          sub={data ? `${data.total_trade_count} trades` : undefined}
          trend={data ? (parseFloat(data.realized_pnl) >= 0 ? 'up' : 'down') : 'neutral'}
          icon={TrendingUp}
        />
        <KPICard
          label="Unrealized P&L"
          value={loading && !data ? '—' : fmtPnL(data?.unrealized_pnl)}
          sub={data ? `${data.open_position_count} open` : undefined}
          trend={data ? (parseFloat(data.unrealized_pnl) >= 0 ? 'up' : 'down') : 'neutral'}
          icon={BarChart2}
        />
        <KPICard
          label="Max Drawdown"
          value={data ? fmtPct(data.drawdown.max_drawdown_pct) : '—'}
          sub={data ? `current ${fmtPct(data.drawdown.current_drawdown_pct)}` : undefined}
          trend={data && data.drawdown.max_drawdown_pct > 0.1 ? 'down' : 'neutral'}
          icon={TrendingDown}
        />
      </div>
    </div>
  )
}
```

- [ ] **Step 2: Create `PortfolioAllocationChart.tsx`**

```tsx
// frontend/src/components/charts/PortfolioAllocationChart.tsx
import { Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import type { StrategyAllocation } from '@/lib/api'

const COLORS = ['#3b82f6', '#00d4a8', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4']

interface Props {
  data: StrategyAllocation[]
  loading: boolean
}

interface TooltipProps {
  active?: boolean
  payload?: Array<{ name: string; value: number; payload: StrategyAllocation }>
}

function CustomTooltip({ active, payload }: TooltipProps) {
  if (!active || !payload?.length) return null
  const item = payload[0].payload
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[11px] text-slate-300">{item.strategy_name}</p>
      <p className="font-mono text-[11px] text-accent-blue">{(item.pct_of_equity * 100).toFixed(1)}% of equity</p>
      <p className="font-mono text-[10px] text-slate-500">{item.open_trade_count} open trades</p>
    </div>
  )
}

export function PortfolioAllocationChart({ data, loading }: Props) {
  if (loading && !data.length) {
    return (
      <div className="panel p-5 h-[240px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  if (!data.length) {
    return (
      <div className="panel p-5 h-[240px] flex flex-col items-center justify-center gap-2 border-dashed">
        <span className="font-mono text-[11px] text-slate-600">No open positions</span>
      </div>
    )
  }

  const chartData = data.map((d) => ({
    ...d,
    value: d.pct_of_equity * 100,
  }))

  return (
    <div className="panel p-5">
      <span className="panel-header block mb-4">Capital Allocation</span>
      <ResponsiveContainer width="100%" height={180}>
        <PieChart>
          <Pie
            data={chartData}
            dataKey="value"
            nameKey="strategy_name"
            cx="50%"
            cy="50%"
            outerRadius={70}
            innerRadius={40}
            strokeWidth={0}
          >
            {chartData.map((_, i) => (
              <Cell key={i} fill={COLORS[i % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip content={<CustomTooltip />} />
          <Legend
            formatter={(value) => (
              <span className="font-mono text-[10px] text-slate-400">{value}</span>
            )}
          />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}
```

- [ ] **Step 3: Create `ExposureHeatmap.tsx`**

```tsx
// frontend/src/components/ExposureHeatmap.tsx
import type { ExposureReport } from '@/lib/api'

interface Props {
  data: ExposureReport | null
  loading: boolean
}

function intensity(pct: number): string {
  if (pct >= 0.3) return 'bg-accent-red/30 border-accent-red/40 text-accent-red'
  if (pct >= 0.2) return 'bg-accent-amber/20 border-accent-amber/30 text-accent-amber'
  if (pct >= 0.1) return 'bg-accent-blue/15 border-accent-blue/25 text-accent-blue'
  return 'bg-surface-700 border-border-subtle text-slate-400'
}

export function ExposureHeatmap({ data, loading }: Props) {
  if (loading && !data) {
    return (
      <div className="panel p-5 h-[240px] flex items-center justify-center">
        <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
      </div>
    )
  }

  return (
    <div className="panel p-5">
      <span className="panel-header block mb-4">Exposure Heatmap</span>

      {data?.by_symbol.length ? (
        <div className="mb-3">
          <p className="font-mono text-[9px] text-slate-600 mb-2 uppercase tracking-wider">By Symbol</p>
          <div className="flex flex-wrap gap-1.5">
            {data.by_symbol.map((s) => (
              <div
                key={s.symbol}
                className={`flex flex-col items-center px-2.5 py-1.5 rounded border ${intensity(s.pct_of_equity)}`}
              >
                <span className="font-mono text-[10px] font-semibold">{s.symbol.split('/')[0]}</span>
                <span className="font-mono text-[9px] opacity-80">{(s.pct_of_equity * 100).toFixed(1)}%</span>
                <span className="font-mono text-[8px] opacity-50">{s.sector.replace('_', ' ')}</span>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {data?.by_sector.length ? (
        <div>
          <p className="font-mono text-[9px] text-slate-600 mb-2 uppercase tracking-wider">By Sector</p>
          <div className="flex flex-wrap gap-1.5">
            {data.by_sector.map((s) => (
              <div
                key={s.sector}
                className={`flex flex-col items-center px-2.5 py-1.5 rounded border ${intensity(s.pct_of_equity)}`}
              >
                <span className="font-mono text-[10px] font-semibold">{s.sector.replace(/_/g, ' ')}</span>
                <span className="font-mono text-[9px] opacity-80">{(s.pct_of_equity * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      {(!data?.by_symbol.length && !data?.by_sector.length) && (
        <div className="flex items-center justify-center h-24">
          <span className="font-mono text-[11px] text-slate-600">No open positions</span>
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 4: Create `DrawdownChart.tsx`**

```tsx
// frontend/src/components/charts/DrawdownChart.tsx
import { useState } from 'react'
import {
  Area, AreaChart, CartesianGrid, ReferenceLine,
  ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import type { DrawdownReport, TimeWindow } from '@/lib/api'

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

interface Props {
  data: DrawdownReport | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

interface TipProps {
  active?: boolean
  payload?: Array<{ payload: { timestamp: string; drawdown_pct: number } }>
}

function CustomTooltip({ active, payload }: TipProps) {
  if (!active || !payload?.length) return null
  const pt = payload[0].payload
  return (
    <div className="chart-tooltip">
      <p className="font-mono text-[10px] text-slate-500 mb-1">
        {new Date(pt.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
      </p>
      <p className="font-mono text-[12px] text-accent-red">-{pt.drawdown_pct.toFixed(2)}%</p>
    </div>
  )
}

export function DrawdownChart({ data, loading, window, onWindowChange }: Props) {
  const summary = data?.summary
  const chartData = data?.curve.map((p) => ({
    timestamp: p.timestamp,
    drawdown_pct: p.drawdown_pct,
  })) ?? []

  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <span className="panel-header">Drawdown</span>
          {summary && (
            <span className="ml-3 font-mono text-[10px] text-accent-red">
              max {(summary.max_drawdown_pct * 100).toFixed(2)}%
            </span>
          )}
        </div>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-red/50 text-accent-red bg-accent-red/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {loading && !data ? (
        <div className="h-[180px] flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
        </div>
      ) : chartData.length === 0 ? (
        <div className="h-[180px] flex items-center justify-center border border-dashed border-border-subtle rounded">
          <span className="font-mono text-[11px] text-slate-600">No drawdown data</span>
        </div>
      ) : (
        <ResponsiveContainer width="100%" height={180}>
          <AreaChart data={chartData} margin={{ top: 4, right: 4, bottom: 0, left: 0 }}>
            <defs>
              <linearGradient id="ddFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#ef4444" stopOpacity={0.18} />
                <stop offset="100%" stopColor="#ef4444" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="2 4" stroke="#1a2035" vertical={false} />
            <XAxis
              dataKey="timestamp"
              tickFormatter={(t) => new Date(t).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })}
              tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
              axisLine={false} tickLine={false} minTickGap={60}
            />
            <YAxis
              tickFormatter={(v) => `-${v.toFixed(1)}%`}
              tick={{ fill: '#475569', fontSize: 9, fontFamily: 'JetBrains Mono' }}
              axisLine={false} tickLine={false} width={52}
            />
            <ReferenceLine y={0} stroke="#232d45" strokeWidth={1} />
            <Tooltip content={<CustomTooltip />} />
            <Area
              type="monotone" dataKey="drawdown_pct"
              stroke="#ef4444" strokeWidth={1.5}
              fill="url(#ddFill)" dot={false}
              activeDot={{ r: 3, fill: '#ef4444', stroke: '#06070a', strokeWidth: 2 }}
            />
          </AreaChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}
```

- [ ] **Step 5: Create `StrategyComparisonTable.tsx`**

```tsx
// frontend/src/components/StrategyComparisonTable.tsx
import type { StrategyComparison, TimeWindow } from '@/lib/api'

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

interface Props {
  data: StrategyComparison[]
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

function fmtPnL(v: string) {
  const n = parseFloat(v)
  return (n >= 0 ? '+$' : '-$') + Math.abs(n).toFixed(2)
}

function fmtPct(v: number) { return (v * 100).toFixed(1) + '%' }

function fmtOpt(v: number | null | undefined, decimals = 2) {
  return v != null ? v.toFixed(decimals) : '—'
}

export function StrategyComparisonTable({ data, loading, window, onWindowChange }: Props) {
  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Strategy Comparison</span>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {loading && !data.length ? (
        <div className="h-20 flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
        </div>
      ) : !data.length ? (
        <div className="h-20 flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600">No closed trades in window</span>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-border-subtle">
                {['Strategy', 'Trades', 'Win Rate', 'P&L', 'Sharpe', 'PF', 'Max DD', 'Expectancy'].map((h) => (
                  <th key={h} className="text-left pb-2 font-mono text-[9px] text-slate-600 uppercase tracking-wider pr-4">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((s) => (
                <tr key={s.strategy_id} className="border-b border-border-subtle/30 hover:bg-surface-700/30 transition-colors">
                  <td className="py-2 pr-4 font-mono text-[11px] text-slate-300">{s.strategy_name}</td>
                  <td className="py-2 pr-4 font-mono text-[11px] text-slate-400">{s.total_trades}</td>
                  <td className={`py-2 pr-4 font-mono text-[11px] ${s.win_rate >= 0.5 ? 'text-accent-green' : 'text-accent-red'}`}>
                    {fmtPct(s.win_rate)}
                  </td>
                  <td className={`py-2 pr-4 font-mono text-[11px] ${parseFloat(s.total_pnl) >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
                    {fmtPnL(s.total_pnl)}
                  </td>
                  <td className={`py-2 pr-4 font-mono text-[11px] ${(s.sharpe_ratio ?? 0) >= 1 ? 'text-accent-green' : 'text-slate-400'}`}>
                    {fmtOpt(s.sharpe_ratio)}
                  </td>
                  <td className={`py-2 pr-4 font-mono text-[11px] ${(s.profit_factor ?? 0) >= 1.5 ? 'text-accent-green' : 'text-slate-400'}`}>
                    {fmtOpt(s.profit_factor)}
                  </td>
                  <td className={`py-2 pr-4 font-mono text-[11px] ${s.max_drawdown_pct > 0.1 ? 'text-accent-red' : 'text-slate-400'}`}>
                    {(s.max_drawdown_pct * 100).toFixed(1)}%
                  </td>
                  <td className={`py-2 font-mono text-[11px] ${s.expectancy && parseFloat(s.expectancy) >= 0 ? 'text-accent-green' : 'text-accent-red'}`}>
                    {s.expectancy != null ? `$${parseFloat(s.expectancy).toFixed(2)}` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 6: Create `AdvancedAnalyticsSection.tsx`**

```tsx
// frontend/src/components/AdvancedAnalyticsSection.tsx
import type { PerformanceAnalytics, TimeWindow } from '@/lib/api'

const WINDOWS: TimeWindow[] = ['daily', 'weekly', 'monthly', 'all']

interface Props {
  data: PerformanceAnalytics | null
  loading: boolean
  window: TimeWindow
  onWindowChange: (w: TimeWindow) => void
}

interface MetricProps {
  label: string
  value: string
  good?: boolean | null
}

function Metric({ label, value, good }: MetricProps) {
  const color = good == null ? 'text-slate-300' : good ? 'text-accent-green' : 'text-accent-red'
  return (
    <div className="flex flex-col gap-0.5 p-3 rounded bg-surface-700 border border-border-subtle">
      <span className="font-mono text-[9px] text-slate-600 uppercase tracking-wider">{label}</span>
      <span className={`font-mono text-[16px] font-semibold leading-tight ${color}`}>{value}</span>
    </div>
  )
}

function fmt(v: number | null | undefined, dec = 2): string {
  return v != null ? v.toFixed(dec) : '—'
}

function fmtPct(v: number | null | undefined): string {
  return v != null ? (v * 100).toFixed(2) + '%' : '—'
}

export function AdvancedAnalyticsSection({ data, loading, window, onWindowChange }: Props) {
  return (
    <div className="panel p-5">
      <div className="flex items-center justify-between mb-4">
        <span className="panel-header">Performance Analytics</span>
        <div className="flex gap-1">
          {WINDOWS.map((w) => (
            <button
              key={w}
              onClick={() => onWindowChange(w)}
              className={`font-mono text-[10px] px-2 py-0.5 rounded border transition-colors ${
                window === w
                  ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10'
                  : 'border-border-subtle text-slate-600 hover:text-slate-400'
              }`}
            >
              {w.toUpperCase()}
            </button>
          ))}
        </div>
      </div>

      {loading && !data ? (
        <div className="h-20 flex items-center justify-center">
          <span className="font-mono text-[11px] text-slate-600 tracking-widest">LOADING…</span>
        </div>
      ) : (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          <Metric
            label="Sharpe Ratio"
            value={fmt(data?.sharpe_ratio)}
            good={data?.sharpe_ratio != null ? data.sharpe_ratio >= 1 : null}
          />
          <Metric
            label="Sortino Ratio"
            value={fmt(data?.sortino_ratio)}
            good={data?.sortino_ratio != null ? data.sortino_ratio >= 1 : null}
          />
          <Metric
            label="Calmar Ratio"
            value={fmt(data?.calmar_ratio)}
            good={data?.calmar_ratio != null ? data.calmar_ratio >= 0.5 : null}
          />
          <Metric
            label="Profit Factor"
            value={fmt(data?.profit_factor)}
            good={data?.profit_factor != null ? data.profit_factor >= 1.5 : null}
          />
          <Metric
            label="Expectancy"
            value={data?.expectancy != null ? `$${parseFloat(data.expectancy).toFixed(2)}` : '—'}
            good={data?.expectancy != null ? parseFloat(data.expectancy) >= 0 : null}
          />
          <Metric
            label="Max Drawdown"
            value={fmtPct(data?.max_drawdown_pct)}
            good={data?.max_drawdown_pct != null ? data.max_drawdown_pct < 0.1 : null}
          />
          <Metric
            label="Recovery Factor"
            value={fmt(data?.recovery_factor)}
            good={data?.recovery_factor != null ? data.recovery_factor >= 1 : null}
          />
          <Metric
            label="CAGR"
            value={fmtPct(data?.cagr)}
            good={data?.cagr != null ? data.cagr >= 0 : null}
          />
        </div>
      )}
    </div>
  )
}
```

- [ ] **Step 7: Typecheck**

```
cd frontend && npm run typecheck
```

- [ ] **Step 8: Commit**

```bash
git add frontend/src/components/PortfolioOverviewPanel.tsx \
  frontend/src/components/charts/PortfolioAllocationChart.tsx \
  frontend/src/components/ExposureHeatmap.tsx \
  frontend/src/components/charts/DrawdownChart.tsx \
  frontend/src/components/StrategyComparisonTable.tsx \
  frontend/src/components/AdvancedAnalyticsSection.tsx
git commit -m "feat: portfolio components"
```

---

## Task 12: Dashboard Integration

**Files:**
- Modify: `frontend/src/components/layout/Sidebar.tsx`
- Modify: `frontend/src/pages/Dashboard.tsx`

- [ ] **Step 1: Update `Sidebar.tsx`**

Add `'portfolio'` to `NavSection` type and `NAV_ITEMS`. Also update the version string.

Replace:
```typescript
export type NavSection =
  | 'overview'
  | 'positions'
  | 'trades'
  | 'strategies'
  | 'risk'
  | 'infrastructure'
  | 'ai'
  | 'integrations'
```

With:
```typescript
export type NavSection =
  | 'overview'
  | 'positions'
  | 'trades'
  | 'strategies'
  | 'risk'
  | 'portfolio'
  | 'infrastructure'
  | 'ai'
  | 'integrations'
```

Add import for `PieChart` icon:
```typescript
import {
  Activity,
  BrainCircuit,
  Clock,
  Cpu,
  LayoutDashboard,
  Layers,
  Link2,
  type LucideIcon,
  PieChart,
  Server,
  Shield,
  Wifi,
  WifiOff,
} from 'lucide-react'
```

Add portfolio item to `NAV_ITEMS` after the `risk` entry:
```typescript
  { id: 'portfolio', label: 'Portfolio', icon: PieChart, group: 'ANALYTICS' },
```

Add `'ANALYTICS'` to the `GROUPS` array (before `'AI'`):
```typescript
const GROUPS = ['OVERVIEW', 'TRADING', 'RISK', 'ANALYTICS', 'AI', 'SYSTEM']
```

Update the version string at the bottom:
```typescript
<span className="font-mono text-[10px] text-slate-700 block">v8.0.0 · Phase 8</span>
```

- [ ] **Step 2: Update `Dashboard.tsx`**

Add imports at the top (after existing component imports):
```typescript
import { AdvancedAnalyticsSection } from '@/components/AdvancedAnalyticsSection'
import { DrawdownChart } from '@/components/charts/DrawdownChart'
import { ExposureHeatmap } from '@/components/ExposureHeatmap'
import { PortfolioAllocationChart } from '@/components/charts/PortfolioAllocationChart'
import { PortfolioOverviewPanel } from '@/components/PortfolioOverviewPanel'
import { StrategyComparisonTable } from '@/components/StrategyComparisonTable'
import { useDrawdown } from '@/hooks/useDrawdown'
import { useExposureData } from '@/hooks/useExposureData'
import { usePortfolioAllocation } from '@/hooks/usePortfolioAllocation'
import { usePortfolioAnalytics } from '@/hooks/usePortfolioAnalytics'
import { usePortfolioOverview } from '@/hooks/usePortfolioOverview'
import { useStrategyComparison } from '@/hooks/useStrategyComparison'
import type { TimeWindow } from '@/lib/api'
```

Add portfolio state and hooks inside the `Dashboard` component function, after the existing hooks:
```typescript
  const [portfolioWindow, setPortfolioWindow] = useState<TimeWindow>('all')
  const { data: portfolioOverview, loading: portfolioLoading } = usePortfolioOverview(portfolioWindow, 30_000)
  const { data: portfolioAnalytics, loading: analyticsLoading } = usePortfolioAnalytics(portfolioWindow, 30_000)
  const { data: drawdownData, loading: drawdownLoading } = useDrawdown(portfolioWindow, 30_000)
  const { data: allocationData, loading: allocationLoading } = usePortfolioAllocation(30_000)
  const { data: comparisonData, loading: comparisonLoading } = useStrategyComparison(portfolioWindow, 30_000)
  const { data: exposureData, loading: exposureLoading } = useExposureData(30_000)
```

Add the portfolio section inside the `{section === ...}` blocks, after the `{section === 'risk' && ...}` block:

```tsx
            {/* ── PORTFOLIO ──────────────────────────────────────────────── */}
            {section === 'portfolio' && (
              <>
                <PortfolioOverviewPanel
                  data={portfolioOverview}
                  loading={portfolioLoading}
                  window={portfolioWindow}
                  onWindowChange={setPortfolioWindow}
                />
                <div className="grid grid-cols-12 gap-4">
                  <div className="col-span-12 lg:col-span-5">
                    <PortfolioAllocationChart data={allocationData} loading={allocationLoading} />
                  </div>
                  <div className="col-span-12 lg:col-span-7">
                    <ExposureHeatmap data={exposureData} loading={exposureLoading} />
                  </div>
                </div>
                <DrawdownChart
                  data={drawdownData}
                  loading={drawdownLoading}
                  window={portfolioWindow}
                  onWindowChange={setPortfolioWindow}
                />
                <StrategyComparisonTable
                  data={comparisonData}
                  loading={comparisonLoading}
                  window={portfolioWindow}
                  onWindowChange={setPortfolioWindow}
                />
                <AdvancedAnalyticsSection
                  data={portfolioAnalytics}
                  loading={analyticsLoading}
                  window={portfolioWindow}
                  onWindowChange={setPortfolioWindow}
                />
              </>
            )}
```

- [ ] **Step 3: Typecheck**

```
cd frontend && npm run typecheck
```

Expected: no errors

- [ ] **Step 4: Lint**

```
cd frontend && npm run lint
```

- [ ] **Step 5: Run full backend test suite — no regressions**

```
cd backend && pytest -v 2>&1 | tail -30
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/layout/Sidebar.tsx frontend/src/pages/Dashboard.tsx
git commit -m "feat: portfolio dashboard section"
```

---

## Task 13: Final Integration Commit

- [ ] **Step 1: Run full backend test suite**

```
cd backend && pytest -v
```

Expected: all tests pass

- [ ] **Step 2: Run frontend typecheck**

```
cd frontend && npm run typecheck
```

Expected: no errors

- [ ] **Step 3: Git commit**

```bash
git add -A
git commit -m "Phase 8 complete - portfolio analytics"
```
