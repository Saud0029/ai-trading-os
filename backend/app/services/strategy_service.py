import uuid as _uuid
from typing import Any

from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import logger
from app.engine.events import EventType, TradingEvent, event_bus
from app.models.strategy_instance import StrategyInstance
from app.schemas.strategy import StrategyCreateRequest, StrategySignalOut
from app.strategies.base import StrategyConfig, StrategyState
from app.strategies.manager import StrategyManager, strategy_manager
from app.strategies.market_data import generate_candles


class StrategyService:
    def __init__(self, manager: StrategyManager) -> None:
        self.manager = manager

    async def create_strategy(self, req: StrategyCreateRequest) -> dict[str, Any]:
        import app.strategies  # noqa: F401

        strategy_id = (
            f"{req.impl}_{req.symbol.replace('/', '_')}_{_uuid.uuid4().hex[:8]}"
        )
        config = StrategyConfig(
            strategy_id=strategy_id,
            impl=req.impl,
            symbol=req.symbol,
            timeframe=req.timeframe,
            params=req.params,
            max_open_trades=req.max_open_trades,
        )
        instance = self.manager.create(config)

        async with SessionLocal() as db:
            record = StrategyInstance(
                strategy_id=strategy_id,
                impl=req.impl,
                symbol=req.symbol,
                state="running",
                config_json=config.model_dump_json(),
                mode=settings.MODE,
            )
            db.add(record)
            await db.commit()

        await event_bus.publish(
            TradingEvent(
                event_type=EventType.STRATEGY_STARTED,
                data={"strategy_id": strategy_id, "impl": req.impl, "symbol": req.symbol},
            )
        )
        logger.info("strategy_created", strategy_id=strategy_id, impl=req.impl)
        return instance.get_metrics()

    async def stop_strategy(self, strategy_id: str) -> dict[str, Any]:
        instance = self.manager.stop(strategy_id)
        async with SessionLocal() as db:
            record = await db.scalar(
                select(StrategyInstance).where(
                    StrategyInstance.strategy_id == strategy_id
                )
            )
            if record:
                record.state = "stopped"
                await db.commit()
        await event_bus.publish(
            TradingEvent(
                event_type=EventType.STRATEGY_STOPPED,
                data={"strategy_id": strategy_id},
            )
        )
        return instance.get_metrics()

    async def pause_strategy(self, strategy_id: str) -> dict[str, Any]:
        instance = self.manager.pause(strategy_id)
        async with SessionLocal() as db:
            record = await db.scalar(
                select(StrategyInstance).where(
                    StrategyInstance.strategy_id == strategy_id
                )
            )
            if record:
                record.state = "paused"
                await db.commit()
        await event_bus.publish(
            TradingEvent(
                event_type=EventType.STRATEGY_PAUSED,
                data={"strategy_id": strategy_id},
            )
        )
        return instance.get_metrics()

    async def resume_strategy(self, strategy_id: str) -> dict[str, Any]:
        instance = self.manager.resume(strategy_id)
        async with SessionLocal() as db:
            record = await db.scalar(
                select(StrategyInstance).where(
                    StrategyInstance.strategy_id == strategy_id
                )
            )
            if record:
                record.state = "running"
                await db.commit()
        return instance.get_metrics()

    async def remove_strategy(self, strategy_id: str) -> None:
        self.manager.remove(strategy_id)
        async with SessionLocal() as db:
            record = await db.scalar(
                select(StrategyInstance).where(
                    StrategyInstance.strategy_id == strategy_id
                )
            )
            if record:
                await db.delete(record)
                await db.commit()

    async def analyze_strategy(self, strategy_id: str) -> StrategySignalOut:
        instance = self.manager.get(strategy_id)
        if instance.state != StrategyState.RUNNING:
            raise ValueError(f"Strategy '{strategy_id}' is not running (state={instance.state.value})")
        candles = generate_candles(instance.config.symbol, count=100)
        signal = instance.analyze(candles)
        await event_bus.publish(
            TradingEvent(
                event_type=EventType.STRATEGY_SIGNAL,
                data={
                    "strategy_id": strategy_id,
                    "action": signal.action,
                    "symbol": signal.symbol,
                    "confidence": signal.confidence,
                },
            )
        )
        return StrategySignalOut(
            strategy_id=strategy_id,
            action=signal.action,
            symbol=signal.symbol,
            confidence=signal.confidence,
            metadata=signal.metadata,
        )

    def list_strategies(self) -> list[dict[str, Any]]:
        return self.manager.list_all()

    def leaderboard(self) -> list[dict[str, Any]]:
        return self.manager.leaderboard()

    def get_available(self) -> list[str]:
        import app.strategies  # noqa: F401
        from app.strategies.registry import list_all
        return list_all()


strategy_service = StrategyService(manager=strategy_manager)
