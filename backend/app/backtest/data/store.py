from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.backtest.schemas import OHLCVBar
from app.core.database import SessionLocal
from app.models.ohlcv import OHLCVBar as OHLCVBarModel


@dataclass
class DateRange:
    start: datetime
    end: datetime


async def fetch_bars(
    symbol: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> list[OHLCVBar]:
    """Fetch bars from DB ordered by open_time ascending."""
    async with SessionLocal() as session:
        result = await session.execute(
            select(OHLCVBarModel)
            .where(
                OHLCVBarModel.symbol == symbol,
                OHLCVBarModel.timeframe == timeframe,
                OHLCVBarModel.open_time >= start,
                OHLCVBarModel.open_time < end,
                OHLCVBarModel.is_partial.is_(False),
            )
            .order_by(OHLCVBarModel.open_time.asc())
        )
        rows = result.scalars().all()
    return [
        OHLCVBar(
            symbol=row.symbol,
            timeframe=row.timeframe,
            open_time=row.open_time,
            open=float(row.open),
            high=float(row.high),
            low=float(row.low),
            close=float(row.close),
            volume=float(row.volume),
            source=row.source,
            is_partial=row.is_partial,
        )
        for row in rows
    ]


async def write_bars(bars: list[OHLCVBar]) -> None:
    """Bulk upsert bars — conflict on (symbol, timeframe, open_time) is a no-op."""
    if not bars:
        return
    values = [
        {
            "symbol": b.symbol,
            "timeframe": b.timeframe,
            "open_time": b.open_time,
            "open": b.open,
            "high": b.high,
            "low": b.low,
            "close": b.close,
            "volume": b.volume,
            "source": b.source,
            "is_partial": b.is_partial,
        }
        for b in bars
    ]
    stmt = (
        insert(OHLCVBarModel)
        .values(values)
        .on_conflict_do_nothing(index_elements=["symbol", "timeframe", "open_time"])
    )
    async with SessionLocal() as session:
        await session.execute(stmt)
        await session.commit()


async def detect_gaps(
    symbol: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> list[DateRange]:
    """Identify contiguous missing windows in the stored data."""
    bars = await fetch_bars(symbol, timeframe, start, end)
    if not bars:
        return [DateRange(start=start, end=end)]

    interval_seconds = _timeframe_to_seconds(timeframe)
    gaps: list[DateRange] = []

    # Gap before first bar
    if bars[0].open_time > start:
        gaps.append(DateRange(start=start, end=bars[0].open_time))

    # Gaps between consecutive bars
    for i in range(len(bars) - 1):
        expected_next = datetime.fromtimestamp(
            bars[i].open_time.timestamp() + interval_seconds,
            tz=bars[i].open_time.tzinfo,
        )
        if bars[i + 1].open_time > expected_next:
            gaps.append(DateRange(start=expected_next, end=bars[i + 1].open_time))

    # Gap after last bar
    last_expected_end = datetime.fromtimestamp(
        bars[-1].open_time.timestamp() + interval_seconds,
        tz=bars[-1].open_time.tzinfo,
    )
    if last_expected_end < end:
        gaps.append(DateRange(start=last_expected_end, end=end))

    return gaps


def _timeframe_to_seconds(timeframe: str) -> int:
    mapping = {"1m": 60, "5m": 300, "15m": 900, "1h": 3600, "4h": 14400, "1d": 86400}
    return mapping.get(timeframe, 3600)
