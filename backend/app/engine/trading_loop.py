from __future__ import annotations

import asyncio
import json
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from app.core.logging import logger
from app.engine.account import get_balance, get_daily_pnl, set_balance, update_daily_pnl
from app.engine.broker.base import OrderRequest
from app.engine.broker.paper import PaperBroker
from app.engine.candle_builder import candle_builder, normalize_symbol
from app.engine.events import EventType, TradingEvent, event_bus
from app.engine.pnl import calc_avg_entry, calc_realized_pnl, calc_unrealized_pnl
from app.engine.risk import risk_engine
from app.engine.sizing import calc_position_size
from app.integrations.events import IntegrationChannel
from app.strategies.base import Signal, StrategyState
from app.strategies.manager import strategy_manager

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession
    from app.strategies.base import Candle

_DEFAULT_RISK_PCT = Decimal("0.01")
_STOP_LOSS_PCT = Decimal("0.02")
_TAKE_PROFIT_PCT = Decimal("0.04")
_MIN_CANDLES = 20


class TradingLoop:
    def __init__(self) -> None:
        self._broker = PaperBroker()
        self._stop_event: asyncio.Event | None = None

    async def start(self) -> None:
        self._stop_event = asyncio.Event()
        logger.info("trading_loop_starting")
        await self._run()

    async def stop(self) -> None:
        if self._stop_event is not None:
            self._stop_event.set()

    # ── Main loop ────────────────────────────────────────────────────────────

    async def _run(self) -> None:
        from app.core.redis import get_redis
        redis = await get_redis()
        pubsub = redis.pubsub()
        await pubsub.subscribe(IntegrationChannel.MARKET_TICK)
        logger.info("trading_loop_subscribed")
        try:
            async for message in pubsub.listen():
                if self._stop_event is not None and self._stop_event.is_set():
                    break
                if message["type"] != "message":
                    continue
                try:
                    data = json.loads(message["data"])
                    await self._handle_tick(data)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning("trading_loop_tick_error", error=str(exc))
        except asyncio.CancelledError:
            pass
        finally:
            try:
                await pubsub.unsubscribe(IntegrationChannel.MARKET_TICK)
            except Exception:
                pass
        logger.info("trading_loop_stopped")

    async def _handle_tick(self, data: dict[str, Any]) -> None:
        symbol_raw = data.get("symbol", "")
        price = float(data.get("price", 0))
        ts_str = data.get("timestamp", "")
        if not symbol_raw or not price:
            return

        try:
            ts = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            ts = datetime.now(timezone.utc)

        completed_candle = candle_builder.update(symbol_raw, price, ts)
        current_price = Decimal(str(round(price, 8)))

        from app.core.database import SessionLocal
        async with SessionLocal() as db:
            await self._check_exits(symbol_raw, current_price, db)

            if completed_candle is not None:
                symbol = normalize_symbol(symbol_raw)
                candles = candle_builder.get_candles(symbol)
                if len(candles) >= _MIN_CANDLES:
                    await self._run_strategies(symbol, candles, current_price, db)

    # ── Strategy execution ───────────────────────────────────────────────────

    async def _run_strategies(
        self,
        symbol: str,
        candles: list[Candle],
        current_price: Decimal,
        db: AsyncSession,
    ) -> None:
        for strategy in list(strategy_manager._instances.values()):
            if strategy.state != StrategyState.RUNNING:
                continue
            if strategy.config.symbol != symbol:
                continue
            try:
                signal = strategy.analyze(candles)
                if signal.action in ("buy", "sell"):
                    await event_bus.publish(TradingEvent(
                        event_type=EventType.STRATEGY_SIGNAL,
                        data={
                            "strategy_id": strategy.config.strategy_id,
                            "symbol": symbol,
                            "action": signal.action,
                            "confidence": signal.confidence,
                            "status": "pending",  # execution not yet confirmed
                        },
                    ))
                    await self._execute_signal(strategy, signal, current_price, db)
            except Exception as exc:
                logger.warning(
                    "strategy_run_error",
                    strategy_id=strategy.config.strategy_id,
                    error=str(exc),
                )

    async def _execute_signal(
        self,
        strategy: Any,
        signal: Signal,
        price: Decimal,
        db: AsyncSession,
    ) -> None:
        from sqlalchemy import select
        from app.models.position import Position
        from app.models.trade import Trade

        result = await db.execute(
            select(Trade).where(
                Trade.strategy_id == strategy.config.strategy_id,
                Trade.status == "open",
            )
        )
        strategy_open = result.scalars().all()
        if len(strategy_open) >= strategy.config.max_open_trades:
            logger.debug(
                "max_open_trades_reached",
                strategy_id=strategy.config.strategy_id,
                open_count=len(strategy_open),
                max=strategy.config.max_open_trades,
            )
            return

        entry_price = signal.entry_price or price
        stop_loss = signal.stop_loss
        take_profit = signal.take_profit
        side = "long" if signal.action == "buy" else "short"

        if stop_loss is None:
            stop_loss = (
                entry_price * (1 - _STOP_LOSS_PCT)
                if side == "long"
                else entry_price * (1 + _STOP_LOSS_PCT)
            )
        if take_profit is None:
            take_profit = (
                entry_price * (1 + _TAKE_PROFIT_PCT)
                if side == "long"
                else entry_price * (1 - _TAKE_PROFIT_PCT)
            )

        # Balance read-modify-write is safe here because TradingLoop processes
        # one tick at a time in the async for loop — no concurrent execution.
        account_balance = await get_balance()
        daily_pnl = await get_daily_pnl()

        total_result = await db.execute(select(Trade).where(Trade.status == "open"))
        total_open = total_result.scalars().all()

        pos_result = await db.execute(select(Position))
        positions = pos_result.scalars().all()

        unrealized = sum(
            calc_unrealized_pnl(p.side, p.quantity, p.avg_entry_price, p.current_price)
            for p in positions
        )

        risk_result = risk_engine.check_new_trade(
            account_balance=account_balance,
            trade_risk_amount=account_balance * _DEFAULT_RISK_PCT,
            daily_loss=daily_pnl,
            open_trade_count=len(total_open),
            symbol=signal.symbol,
            strategy_open_count=len(strategy_open),
            strategy_max_trades=strategy.config.max_open_trades,
            positions=positions,
            unrealized_pnl=unrealized,
        )

        if not risk_result.approved:
            await event_bus.publish(TradingEvent(
                event_type=EventType.RISK_BREACH,
                data={
                    "strategy_id": strategy.config.strategy_id,
                    "symbol": signal.symbol,
                    "reason": risk_result.reason,
                },
            ))
            logger.info(
                "risk_rejected",
                strategy_id=strategy.config.strategy_id,
                reason=risk_result.reason,
            )
            return

        quantity = calc_position_size(account_balance, _DEFAULT_RISK_PCT, entry_price, stop_loss)

        order = OrderRequest(
            symbol=signal.symbol,
            side=side,
            quantity=quantity,
            fill_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            strategy_id=strategy.config.strategy_id,
        )
        fill = await self._broker.submit_order(order)
        if not fill.success:
            logger.warning("broker_fill_failed", symbol=signal.symbol)
            return

        trade = Trade(
            id=uuid.uuid4(),
            symbol=signal.symbol,
            side=side,
            status="open",
            entry_price=fill.fill_price,
            quantity=fill.filled_quantity,
            stop_loss=stop_loss,
            take_profit=take_profit,
            commission=fill.commission,
            mode="paper",
            strategy_id=strategy.config.strategy_id,
            opened_at=datetime.now(timezone.utc),
        )
        db.add(trade)

        pos_check = await db.execute(
            select(Position).where(Position.symbol == signal.symbol)
        )
        existing_pos = pos_check.scalar_one_or_none()
        if existing_pos is None:
            db.add(Position(
                symbol=signal.symbol,
                side=side,
                quantity=fill.filled_quantity,
                avg_entry_price=fill.fill_price,
                current_price=fill.fill_price,
                unrealized_pnl=Decimal("0"),
                realized_pnl=Decimal("0"),
                mode="paper",
            ))
        else:
            if existing_pos.side != side:
                logger.warning(
                    "position_side_conflict",
                    symbol=signal.symbol,
                    existing_side=existing_pos.side,
                    new_side=side,
                )
                return
            existing_pos.avg_entry_price = calc_avg_entry(
                existing_pos.quantity, existing_pos.avg_entry_price,
                fill.filled_quantity, fill.fill_price,
            )
            existing_pos.quantity += fill.filled_quantity
            existing_pos.current_price = fill.fill_price

        cost = fill.fill_price * fill.filled_quantity + fill.commission
        await set_balance(account_balance - cost)
        await db.commit()

        await event_bus.publish(TradingEvent(
            event_type=EventType.TRADE_OPENED,
            data={
                "trade_id": str(trade.id),
                "symbol": signal.symbol,
                "side": side,
                "entry_price": str(fill.fill_price),
                "quantity": str(fill.filled_quantity),
                "strategy_id": strategy.config.strategy_id,
                "stop_loss": str(stop_loss),
                "take_profit": str(take_profit),
            },
        ))
        await self._telegram_notify(
            f"<b>Trade Opened</b>\n"
            f"Symbol: {signal.symbol}  Side: {side.upper()}\n"
            f"Price: {fill.fill_price}  Qty: {fill.filled_quantity}\n"
            f"Strategy: {strategy.config.strategy_id}"
        )
        logger.info(
            "trade_opened",
            symbol=signal.symbol,
            side=side,
            price=str(fill.fill_price),
            qty=str(fill.filled_quantity),
        )

    # ── SL/TP exit monitoring ────────────────────────────────────────────────

    async def _check_exits(
        self, symbol_raw: str, price: Decimal, db: AsyncSession
    ) -> None:
        symbol = normalize_symbol(symbol_raw)
        from sqlalchemy import select
        from app.models.trade import Trade

        result = await db.execute(
            select(Trade).where(Trade.symbol == symbol, Trade.status == "open")
        )
        for trade in result.scalars().all():
            hit_tp = False
            hit_sl = False
            if trade.side == "long":
                hit_tp = bool(trade.take_profit and price >= trade.take_profit)
                hit_sl = bool(trade.stop_loss and price <= trade.stop_loss)
            else:
                hit_tp = bool(trade.take_profit and price <= trade.take_profit)
                hit_sl = bool(trade.stop_loss and price >= trade.stop_loss)

            if hit_tp or hit_sl:
                try:
                    await self._close_trade(trade, price, db, reason="tp" if hit_tp else "sl")
                except Exception as exc:
                    logger.warning(
                        "close_trade_error",
                        trade_id=str(trade.id),
                        error=str(exc),
                    )

    async def _close_trade(
        self, trade: Any, exit_price: Decimal, db: AsyncSession, reason: str = "manual"
    ) -> None:
        from sqlalchemy import select
        from app.models.position import Position

        fill = await self._broker.close_position(trade.symbol, trade.quantity, exit_price)
        total_commission = trade.commission + fill.commission
        pnl = calc_realized_pnl(
            trade.side, trade.quantity, trade.entry_price, fill.fill_price, total_commission
        )

        trade.status = "closed"
        trade.exit_price = fill.fill_price
        trade.realized_pnl = pnl
        trade.closed_at = datetime.now(timezone.utc)
        trade.commission = total_commission

        pos_result = await db.execute(
            select(Position).where(Position.symbol == trade.symbol)
        )
        pos = pos_result.scalar_one_or_none()
        if pos is not None:
            pos.quantity -= trade.quantity
            pos.realized_pnl += pnl
            if pos.quantity <= Decimal("0"):
                await db.delete(pos)

        proceeds = fill.fill_price * trade.quantity - fill.commission
        account_balance = await get_balance()
        await set_balance(account_balance + proceeds)
        new_daily_pnl = await update_daily_pnl(pnl)
        await db.commit()

        if trade.strategy_id:
            try:
                strategy_manager.get(trade.strategy_id).record_trade(pnl)
            except KeyError:
                pass

        await event_bus.publish(TradingEvent(
            event_type=EventType.TRADE_CLOSED,
            data={
                "trade_id": str(trade.id),
                "symbol": trade.symbol,
                "side": trade.side,
                "exit_price": str(exit_price),
                "realized_pnl": str(pnl),
                "reason": reason,
                "strategy_id": trade.strategy_id,
            },
        ))
        await event_bus.publish(TradingEvent(
            event_type=EventType.PNL_UPDATED,
            data={"daily_pnl": str(new_daily_pnl), "trade_pnl": str(pnl)},
        ))

        pnl_label = f"+{pnl:.2f}" if pnl >= 0 else f"{pnl:.2f}"
        await self._telegram_notify(
            f"<b>Trade Closed ({reason.upper()})</b>\n"
            f"Symbol: {trade.symbol}  Side: {trade.side.upper()}\n"
            f"Entry: {trade.entry_price} → Exit: {exit_price}\n"
            f"PnL: {pnl_label}"
        )
        logger.info(
            "trade_closed",
            symbol=trade.symbol,
            side=trade.side,
            pnl=str(pnl),
            reason=reason,
        )

    # ── Telegram helper ──────────────────────────────────────────────────────

    async def _telegram_notify(self, text: str) -> None:
        try:
            from app.integrations.manager import integration_manager
            telegram = integration_manager.get_by_name("telegram")
            if telegram and hasattr(telegram, "notify"):
                await telegram.notify(text)
        except Exception:
            pass


trading_loop = TradingLoop()
