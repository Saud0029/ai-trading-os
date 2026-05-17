# Phase 8: Portfolio Management & Analytics — Design Spec

**Date:** 2026-05-17
**Status:** Approved

---

## Overview

Phase 8 adds a dedicated portfolio management and analytics layer to the AI Trading OS. All analytics are computed from the existing `trades` and `positions` tables — no new DB tables are required. A new `app/portfolio/` package handles computation; a new `api/portfolio.py` router exposes the results. Frontend gains six new components and seven new hooks.

**Constraint:** Existing architecture (services, engine, models, API routers) is unchanged. Phase 8 only adds new files and registers the new router.

---

## Architecture

### New Backend Package: `app/portfolio/`

```
app/portfolio/
├── __init__.py
├── manager.py        # Assembles full portfolio snapshot (calls other modules)
├── analytics.py      # Sharpe, Sortino, Calmar, CAGR, time-weighted return
├── drawdown.py       # Max drawdown, current drawdown, drawdown duration
├── stats.py          # Win rate, profit factor, avg win/loss, streaks, expectancy
├── allocation.py     # Capital distribution per strategy
├── constraints.py    # Portfolio risk constraint definitions and evaluation
└── time_windows.py   # Time-window helpers: daily / weekly / monthly / all-time
```

Each module is a pure-function library with no shared mutable state. `manager.py` is the only module that queries the DB; all others receive data structures.

### New API Router: `app/api/portfolio.py`

Registered in `app/api/router.py` under prefix `/portfolio`.

| Endpoint | Response |
|----------|----------|
| `GET /api/portfolio/overview` | `PortfolioOverview` |
| `GET /api/portfolio/analytics?window=all` | `PerformanceAnalytics` |
| `GET /api/portfolio/drawdown?window=all` | `DrawdownReport` |
| `GET /api/portfolio/allocation` | `list[StrategyAllocation]` |
| `GET /api/portfolio/strategies/comparison?window=all` | `list[StrategyComparison]` |
| `GET /api/portfolio/stats?window=all` | `TradeStatistics` |
| `GET /api/portfolio/exposure` | `ExposureReport` |

`window` query param accepts: `daily` | `weekly` | `monthly` | `all` (default `all`).

### New Schemas: `app/schemas/portfolio.py`

All Pydantic models. Listed in the Data Models section below.

---

## Portfolio Risk Constraints

Defined in `app/portfolio/constraints.py`. Extends (does not replace) the existing `RiskEngine` in `engine/risk.py`.

| Constraint | Default | Description |
|-----------|---------|-------------|
| `MAX_PORTFOLIO_RISK_PCT` | 10% | Max total open risk as % of equity |
| `MAX_SECTOR_EXPOSURE_PCT` | 40% | Max combined value in any single sector |
| `MAX_STRATEGY_ALLOCATION_PCT` | 50% | Max capital allocated to a single strategy |
| `MAX_SYMBOL_ALLOCATION_PCT` | 30% | Max position value in a single symbol (mirrors existing) |
| `CORRELATION_EXPOSURE_LIMIT` | 0.70 | Max average pairwise PnL correlation across open strategies |

`PortfolioConstraintEvaluator.evaluate(snapshot)` returns a list of `ConstraintViolation` objects (name, current_value, limit, breached: bool). Breached violations are included in the portfolio overview as alerts.

Sector mapping is a static dict (e.g., `BTC/USDT` → `crypto_large_cap`, `ETH/USDT` → `crypto_large_cap`). Correlation is estimated from the rolling 20-trade PnL series per strategy.

---

## Performance Metrics

All implemented in `app/portfolio/analytics.py` as stateless functions receiving an equity curve (list of `float`) and a returns series (list of `float`).

| Metric | Formula / Notes |
|--------|----------------|
| **Sharpe Ratio** | `(mean_return - risk_free) / std_return * sqrt(252)`. Risk-free rate = 0 (crypto). Annualized. |
| **Sortino Ratio** | `mean_return / downside_std * sqrt(252)`. Only negative returns in denominator. |
| **Calmar Ratio** | `CAGR / abs(max_drawdown_pct)`. Zero max drawdown → `None`. |
| **Profit Factor** | `sum(winning_pnl) / abs(sum(losing_pnl))`. No losses → `None`. |
| **Expectancy** | `(win_rate * avg_win) + ((1 - win_rate) * avg_loss)`. Per-trade expected value in USD. |
| **Max Drawdown** | Peak-to-trough as % of peak equity. Computed from equity curve. |
| **Recovery Factor** | `total_net_profit / abs(max_drawdown_usd)`. Max drawdown zero → `None`. |
| **CAGR** | `(final_equity / initial_equity)^(365/days) - 1`. Fewer than 2 days → `None`. |

All ratios return `None` (serialized as `null`) when insufficient data exists rather than raising or returning 0.

---

## Time-Based Analytics

`time_windows.py` provides a `TimeWindow` enum: `DAILY | WEEKLY | MONTHLY | ALL`.

`window_cutoff(window: TimeWindow) -> datetime` returns the UTC start of the window:
- `DAILY` → midnight today UTC
- `WEEKLY` → last Monday midnight UTC
- `MONTHLY` → first day of current month midnight UTC
- `ALL` → `datetime.min` (no filter)

All seven portfolio endpoints accept `?window=` and filter trade data through `window_cutoff` before computing metrics. This means all analytics (Sharpe, drawdown, stats, comparison) are window-scoped.

---

## Module Responsibilities

### `portfolio/manager.py` — `PortfolioManager`

Single async method `get_overview(window)`:
1. Queries closed trades filtered by window and mode.
2. Queries open positions.
3. Calls `analytics.compute_performance()`.
4. Calls `drawdown.compute_drawdown()`.
5. Calls `stats.compute_trade_stats()`.
6. Calls `allocation.compute_allocation()`.
7. Calls `constraints.PortfolioConstraintEvaluator().evaluate()`.
8. Returns `PortfolioOverview`.

Each sub-call is independent; `manager.py` is the only file with DB access.

### `portfolio/drawdown.py`

`compute_drawdown(equity_curve: list[float]) -> DrawdownResult`

Walks the equity curve:
- Tracks running peak.
- At each point: `drawdown_pct = (peak - value) / peak`.
- Records max drawdown, start/end index, duration in bars.
- Returns full drawdown series for charting plus summary stats.

### `portfolio/stats.py`

`compute_trade_stats(trades: list[ClosedTrade]) -> TradeStatistics`

Computes: total trades, win count, loss count, win rate, avg win USD, avg loss USD, largest win, largest loss, max consecutive wins, max consecutive losses, profit factor, expectancy, avg hold duration.

### `portfolio/allocation.py`

`compute_allocation(positions, open_trades, equity) -> list[StrategyAllocation]`

Groups open positions and trades by `strategy_id`. For each strategy: position market value + open risk amount. Computes `pct_of_equity`. Returns sorted list.

### `portfolio/constraints.py`

`PortfolioConstraintEvaluator.evaluate(portfolio_data) -> list[ConstraintViolation]`

Checks all five constraints. Returns list of results with `breached` flag. Non-blocking — violations are reported but do not halt execution (the existing `RiskEngine` already blocks new trades when limits are hit).

---

## Data Models (`schemas/portfolio.py`)

```python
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

class PerformanceAnalytics(BaseModel):
    sharpe_ratio: Optional[float]
    sortino_ratio: Optional[float]
    calmar_ratio: Optional[float]
    profit_factor: Optional[float]
    expectancy: Optional[Decimal]
    max_drawdown_pct: Optional[float]
    recovery_factor: Optional[float]
    cagr: Optional[float]
    window: str

class DrawdownSummary(BaseModel):
    max_drawdown_pct: float
    max_drawdown_usd: Decimal
    current_drawdown_pct: float
    current_drawdown_usd: Decimal
    drawdown_duration_bars: int

class DrawdownReport(BaseModel):
    summary: DrawdownSummary
    curve: list[DrawdownPoint]          # {timestamp, drawdown_pct, equity}
    window: str

class TradeStatistics(BaseModel):
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    avg_win_usd: Optional[Decimal]
    avg_loss_usd: Optional[Decimal]
    largest_win_usd: Optional[Decimal]
    largest_loss_usd: Optional[Decimal]
    max_consecutive_wins: int
    max_consecutive_losses: int
    avg_hold_duration_hours: Optional[float]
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
    sharpe_ratio: Optional[float]
    profit_factor: Optional[float]
    max_drawdown_pct: Optional[float]
    expectancy: Optional[Decimal]
    window: str

class ExposureReport(BaseModel):
    by_symbol: list[SymbolExposure]     # symbol, value, pct_of_equity, sector
    by_strategy: list[StrategyExposure] # strategy_id, value, pct_of_equity
    by_sector: list[SectorExposure]     # sector, value, pct_of_equity
    constraint_violations: list[ConstraintViolation]

class ConstraintViolation(BaseModel):
    name: str
    current_value: float
    limit: float
    breached: bool
    description: str
```

---

## Frontend

### New Components

| Component | File | Chart Library |
|-----------|------|---------------|
| `PortfolioOverviewPanel` | `components/PortfolioOverviewPanel.tsx` | KPICard grids |
| `PortfolioAllocationChart` | `components/charts/PortfolioAllocationChart.tsx` | Recharts PieChart |
| `ExposureHeatmap` | `components/ExposureHeatmap.tsx` | CSS grid cells, color-coded |
| `DrawdownChart` | `components/charts/DrawdownChart.tsx` | Recharts AreaChart |
| `StrategyComparisonTable` | `components/StrategyComparisonTable.tsx` | HTML table |
| `AdvancedAnalyticsSection` | `components/AdvancedAnalyticsSection.tsx` | MetricCard grids |

### New Hooks

```
hooks/usePortfolioOverview.ts    → GET /api/portfolio/overview
hooks/usePortfolioAnalytics.ts   → GET /api/portfolio/analytics?window=
hooks/useDrawdown.ts             → GET /api/portfolio/drawdown?window=
hooks/usePortfolioAllocation.ts  → GET /api/portfolio/allocation
hooks/useStrategyComparison.ts   → GET /api/portfolio/strategies/comparison?window=
hooks/usePortfolioStats.ts       → GET /api/portfolio/stats?window=
hooks/useExposureData.ts         → GET /api/portfolio/exposure
```

All hooks follow the existing pattern (fetch on mount, 30s polling, typed response).

### Dashboard Integration

New "Portfolio & Analytics" section added below the existing Risk section in `Dashboard.tsx`. Renders:
1. `PortfolioOverviewPanel`
2. Row: `PortfolioAllocationChart` + `ExposureHeatmap`
3. `DrawdownChart` (with window selector: daily/weekly/monthly/all)
4. `StrategyComparisonTable` (with window selector)
5. `AdvancedAnalyticsSection`

Existing dashboard panels (P&L, Positions, Risk, Strategies, AI) are untouched.

---

## Tests

| File | Coverage |
|------|----------|
| `tests/test_portfolio_analytics.py` | Sharpe, Sortino, Calmar, profit factor, expectancy, recovery factor, CAGR — all with edge cases (empty, single trade, no losses) |
| `tests/test_portfolio_drawdown.py` | Max drawdown computation, current drawdown, duration; flat/monotone equity edge cases |
| `tests/test_trade_stats.py` | Win rate, consecutive streaks, avg win/loss with various trade distributions |
| `tests/test_portfolio_constraints.py` | All five constraints: passing, at threshold, breached |
| `tests/test_portfolio_api.py` | All seven API endpoints: 200 response, correct schema, window param filtering |

---

## What Does NOT Change

- `engine/pnl.py`, `engine/risk.py`, `engine/sizing.py`, `engine/account.py`
- `services/trading_service.py`, `services/strategy_service.py`
- All existing API routers (`trades`, `positions`, `pnl`, `risk`, `strategies`, `ai`, `integrations`)
- All existing models, schemas, and database tables
- All existing frontend components and hooks
- `docker-compose.yml`, `requirements.txt` (no new dependencies)
