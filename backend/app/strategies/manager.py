from __future__ import annotations

from typing import Any

from app.strategies.base import BaseStrategy, StrategyConfig, StrategyState
from app.strategies.registry import get as registry_get


class StrategyManager:
    def __init__(self) -> None:
        self._instances: dict[str, BaseStrategy] = {}

    def create(self, config: StrategyConfig) -> BaseStrategy:
        cls = registry_get(config.impl)
        instance = cls(config)
        instance.start()
        self._instances[config.strategy_id] = instance
        return instance

    def get(self, strategy_id: str) -> BaseStrategy:
        instance = self._instances.get(strategy_id)
        if instance is None:
            raise KeyError(f"Strategy '{strategy_id}' not found")
        return instance

    def stop(self, strategy_id: str) -> BaseStrategy:
        instance = self.get(strategy_id)
        instance.stop()
        return instance

    def pause(self, strategy_id: str) -> BaseStrategy:
        instance = self.get(strategy_id)
        instance.pause()
        return instance

    def resume(self, strategy_id: str) -> BaseStrategy:
        instance = self.get(strategy_id)
        instance.resume()
        return instance

    def remove(self, strategy_id: str) -> None:
        if strategy_id in self._instances:
            self._instances[strategy_id].stop()
            del self._instances[strategy_id]

    def list_all(self) -> list[dict[str, Any]]:
        return [inst.get_metrics() for inst in self._instances.values()]

    def leaderboard(self) -> list[dict[str, Any]]:
        return sorted(
            self.list_all(),
            key=lambda m: (m["total_trades"], m["profit_factor"]),
            reverse=True,
        )

    @property
    def running_count(self) -> int:
        return sum(
            1 for inst in self._instances.values()
            if inst.state == StrategyState.RUNNING
        )


strategy_manager = StrategyManager()
