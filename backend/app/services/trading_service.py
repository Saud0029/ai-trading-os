import uuid
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy import func, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.engine.account import get_balance, get_daily_pnl, update_daily_pnl
from app.engine.broker.base import OrderRequest
from app.engine.broker.paper import PaperBroker
from app.engine.events import EventBus, EventType, TradingEvent, event_bus
from app.engine.pnl import calc_avg_entry, calc_realized_pnl
from app.engine.risk import RiskEngine, risk_engine
from app.engine.sizing import calc_position_size
from app.models.position import Position
from app.models.trade import Trade
from app.schemas.pnl import DailyPnLPoint, EquityPoint, PnLHistoryResponse, PnLSummary
from app.schemas.trade import TradeOpen


class TradingService:
    def __init__(self, broker: PaperBroker, risk: RiskEngine, bus: EventBus) -> None:
        self.broker = broker
        self.risk = risk
        self.bus = bus

    async def open_trade(self, req: TradeOpen) -> Trade:
        async with SessionLocal() as db:
            balance = await get_balance()
            daily_pnl = await get_daily_pnl()

            open_count: int = (
                await db.scalar(
                    select(func.count()).where(
                        Trade.status == "open", Trade.mode == settings.MODE
                    )
                )
            ) or 0

            positions = list(
                (await db.scalars(select(Position).where(Position.mode == settings.MODE))).all()
            )
            unrealized_pnl = sum((p.unrealized_pnl for p in positions), Decimal("0"))

            strategy_open_count = 0
            strategy_max_trades: Optional[int] = None
            if req.strategy_id:
                strategy_open_count = (
                    await db.scalar(
                        select(func.count()).where(
                            Trade.status == "open",
                            Trade.mode == settings.MODE,
                            Trade.strategy_id == req.strategy_id,
                        )
                    )
                ) or 0
                try:
                    from app.strategies.manager import strategy_manager
                    inst = strategy_manager.get(req.strategy_id)
                    strategy_max_trades = inst.config.max_open_trades
                except (KeyError, AttributeError):
                    pass

            quantity = req.quantity
            if quantity is None:
                if req.stop_loss is None:
                    raise ValueError("stop_loss required when quantity is not provided")
                quantity = calc_position_size(
                    account_balance=balance,
                    risk_pct=self.risk.max_risk_per_trade,
                    entry_price=req.entry_price,
                    stop_loss_price=req.stop_loss,
                )

            trade_risk = (
                abs(req.entry_price - req.stop_loss) * quantity
                if req.stop_loss
                else balance * self.risk.max_risk_per_trade
            )

            check = self.risk.check_new_trade(
                balance,
                trade_risk,
                daily_pnl,
                open_count,
                symbol=req.symbol,
                strategy_open_count=strategy_open_count,
                strategy_max_trades=strategy_max_trades,
                positions=positions,
                unrealized_pnl=unrealized_pnl,
            )
            if not check.approved:
                await self.bus.publish(
                    TradingEvent(
                        event_type=EventType.RISK_BREACH,
                        data={"reason": check.reason, "symbol": req.symbol},
                    )
                )
                raise PermissionError(f"Risk check failed: {check.reason}")

            for warning in check.warnings:
                await self.bus.publish(
                    TradingEvent(
                        event_type=EventType.RISK_WARNING,
                        data={"warning": warning, "symbol": req.symbol},
                    )
                )

            fill = await self.broker.submit_order(
                OrderRequest(
                    symbol=req.symbol,
                    side=req.side,
                    quantity=quantity,
                    fill_price=req.entry_price,
                    stop_loss=req.stop_loss,
                    take_profit=req.take_profit,
                    strategy_id=req.strategy_id,
                )
            )
            if not fill.success:
                raise RuntimeError(f"Order rejected by broker: {fill.error}")

            now = datetime.now(timezone.utc)
            trade = Trade(
                symbol=req.symbol,
                side=req.side,
                status="open",
                entry_price=fill.fill_price,
                quantity=fill.filled_quantity,
                stop_loss=req.stop_loss,
                take_profit=req.take_profit,
                commission=fill.commission,
                mode=settings.MODE,
                strategy_id=req.strategy_id,
                opened_at=now,
            )
            db.add(trade)

            pos = await db.scalar(
                select(Position).where(
                    Position.symbol == req.symbol, Position.mode == settings.MODE
                )
            )
            if pos is None:
                pos = Position(
                    symbol=req.symbol,
                    side=req.side,
                    quantity=fill.filled_quantity,
                    avg_entry_price=fill.fill_price,
                    current_price=fill.fill_price,
                    unrealized_pnl=Decimal("0"),
                    realized_pnl=Decimal("0"),
                    mode=settings.MODE,
                )
                db.add(pos)
            else:
                pos.avg_entry_price = calc_avg_entry(
                    pos.quantity, pos.avg_entry_price, fill.filled_quantity, fill.fill_price
                )
                pos.quantity += fill.filled_quantity
                pos.current_price = fill.fill_price

            await db.commit()
            await db.refresh(trade)

        await self.bus.publish(
            TradingEvent(
                event_type=EventType.TRADE_OPENED,
                data={
                    "trade_id": str(trade.id),
                    "symbol": trade.symbol,
                    "side": trade.side,
                    "quantity": str(trade.quantity),
                    "entry_price": str(trade.entry_price),
                },
            )
        )
        logger.info("trade_opened", trade_id=str(trade.id), symbol=req.symbol)
        return trade

    async def close_trade(self, trade_id: uuid.UUID, exit_price: Decimal) -> Trade:
        async with SessionLocal() as db:
            trade = await db.get(Trade, trade_id)
            if trade is None:
                raise ValueError(f"Trade {trade_id} not found")
            if trade.status != "open":
                raise ValueError(f"Trade {trade_id} is not open (status={trade.status})")

            fill = await self.broker.close_position(
                symbol=trade.symbol,
                quantity=trade.quantity,
                current_price=exit_price,
            )

            total_commission = trade.commission + fill.commission
            pnl = calc_realized_pnl(
                side=trade.side,
                quantity=trade.quantity,
                entry_price=trade.entry_price,
                exit_price=fill.fill_price,
                commission=total_commission,
            )

            now = datetime.now(timezone.utc)
            trade.exit_price = fill.fill_price
            trade.status = "closed"
            trade.realized_pnl = pnl
            trade.commission = total_commission
            trade.closed_at = now

            pos = await db.scalar(
                select(Position).where(
                    Position.symbol == trade.symbol, Position.mode == settings.MODE
                )
            )
            if pos is not None:
                pos.quantity -= trade.quantity
                pos.realized_pnl += pnl
                pos.unrealized_pnl = Decimal("0")
                pos.current_price = exit_price
                if pos.quantity <= 0:
                    await db.delete(pos)

            await db.commit()
            await db.refresh(trade)

        await update_daily_pnl(pnl)
        await self.bus.publish(
            TradingEvent(
                event_type=EventType.TRADE_CLOSED,
                data={
                    "trade_id": str(trade.id),
                    "symbol": trade.symbol,
                    "realized_pnl": str(pnl),
                    "exit_price": str(exit_price),
                },
            )
        )
        logger.info("trade_closed", trade_id=str(trade.id), pnl=str(pnl))
        return trade

    async def get_pnl_summary(self) -> PnLSummary:
        async with SessionLocal() as db:
            balance = await get_balance()
            daily_pnl = await get_daily_pnl()

            positions = list(
                (
                    await db.scalars(select(Position).where(Position.mode == settings.MODE))
                ).all()
            )
            unrealized = sum((p.unrealized_pnl for p in positions), Decimal("0"))
            realized = sum((p.realized_pnl for p in positions), Decimal("0"))

            total_trades: int = (
                await db.scalar(select(func.count()).where(Trade.mode == settings.MODE))
            ) or 0

        return PnLSummary(
            realized_pnl=realized,
            unrealized_pnl=unrealized,
            total_pnl=realized + unrealized,
            daily_pnl=daily_pnl,
            account_balance=balance,
            equity=balance + unrealized,
            open_position_count=len(positions),
            total_trade_count=total_trades,
        )


    async def get_pnl_history(self, days: int = 30) -> PnLHistoryResponse:
        async with SessionLocal() as db:
            balance = await get_balance()
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)

            trades = list(
                (
                    await db.scalars(
                        select(Trade)
                        .where(
                            Trade.mode == settings.MODE,
                            Trade.status == "closed",
                            Trade.closed_at.isnot(None),
                            Trade.closed_at >= cutoff,
                        )
                        .order_by(Trade.closed_at)
                    )
                ).all()
            )

            total_realized = sum(
                (t.realized_pnl for t in trades if t.realized_pnl is not None),
                Decimal("0"),
            )
            initial_equity = balance - total_realized

            equity_points: list[EquityPoint] = []
            running_equity = initial_equity
            for trade in trades:
                running_equity += trade.realized_pnl or Decimal("0")
                if trade.closed_at:
                    equity_points.append(
                        EquityPoint(
                            timestamp=trade.closed_at.isoformat(),
                            equity=running_equity,
                            cumulative_pnl=running_equity - initial_equity,
                        )
                    )

            positions = list(
                (
                    await db.scalars(
                        select(Position).where(Position.mode == settings.MODE)
                    )
                ).all()
            )
            current_unrealized = sum(
                (p.unrealized_pnl for p in positions), Decimal("0")
            )
            equity_points.append(
                EquityPoint(
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    equity=balance + current_unrealized,
                    cumulative_pnl=balance + current_unrealized - initial_equity,
                )
            )

            daily_map: dict[str, tuple[Decimal, int]] = {}
            for trade in trades:
                if trade.closed_at:
                    day = trade.closed_at.date().isoformat()
                    prev_pnl, prev_count = daily_map.get(day, (Decimal("0"), 0))
                    daily_map[day] = (
                        prev_pnl + (trade.realized_pnl or Decimal("0")),
                        prev_count + 1,
                    )

            daily_pnl_list = [
                DailyPnLPoint(date=date, pnl=pnl, trade_count=count)
                for date, (pnl, count) in sorted(daily_map.items())
            ]

        return PnLHistoryResponse(
            equity_curve=equity_points,
            daily_pnl=daily_pnl_list,
            initial_balance=initial_equity,
        )


def create_trading_service() -> TradingService:
    return TradingService(broker=PaperBroker(), risk=risk_engine, bus=event_bus)


trading_service = create_trading_service()
