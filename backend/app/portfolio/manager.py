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
            eq: list[float] = [0.0]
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
            (abs(t.entry_price - t.stop_loss) * t.quantity
             for t in open_trades if t.stop_loss),
            Decimal("0"),
        )

        violation_data = constraints.evaluate_constraints(PortfolioConstraintInput(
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
            constraint_violations=violation_data,
        )


portfolio_manager = PortfolioManager()
