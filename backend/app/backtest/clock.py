from __future__ import annotations

from datetime import datetime


class SimulatedClock:
    """Deterministic clock for backtesting. Advances bar by bar."""

    def __init__(self, start: datetime) -> None:
        self._current = start

    def now(self) -> datetime:
        return self._current

    def advance(self, bar: object) -> None:
        """Advance clock to bar.open_time. bar can be OHLCVBar or any object with open_time."""
        self._current = bar.open_time  # type: ignore[attr-defined]
