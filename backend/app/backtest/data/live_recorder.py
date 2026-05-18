from __future__ import annotations
import asyncio
import json
from datetime import datetime, timezone

import structlog

from app.backtest.data.store import write_bars
from app.backtest.schemas import OHLCVBar
from app.core.redis import get_redis

logger = structlog.get_logger(__name__)

_PRICE_CHANNEL = "price_feed"   # same channel the live feed publisher uses


async def run_live_recorder() -> None:
    """
    Background task. Subscribes to Redis price feed and writes each
    completed candle to ohlcv_bars tagged source=live_feed.

    Expected message format on price_feed channel:
    {
        "symbol": "BTCUSDT",
        "timeframe": "1m",
        "open_time": "<ISO timestamp>",
        "open": 50000.0,
        "high": 50100.0,
        "low": 49900.0,
        "close": 50050.0,
        "volume": 123.45,
        "is_partial": false
    }
    """
    redis = await get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(_PRICE_CHANNEL)
    logger.info("live_recorder subscribed", channel=_PRICE_CHANNEL)

    try:
        async for message in pubsub.listen():
            if message["type"] != "message":
                continue
            try:
                data = json.loads(message["data"])
                # Only record complete (non-partial) candles
                if data.get("is_partial", True):
                    continue
                bar = OHLCVBar(
                    symbol=data["symbol"],
                    timeframe=data.get("timeframe", "1m"),
                    open_time=datetime.fromisoformat(data["open_time"]).replace(tzinfo=timezone.utc),
                    open=float(data["open"]),
                    high=float(data["high"]),
                    low=float(data["low"]),
                    close=float(data["close"]),
                    volume=float(data["volume"]),
                    source="live_feed",
                    is_partial=False,
                )
                await write_bars([bar])
            except Exception as exc:
                logger.warning("live_recorder failed to record bar", error=str(exc))
    except asyncio.CancelledError:
        logger.info("live_recorder shutting down")
        await pubsub.unsubscribe(_PRICE_CHANNEL)
        raise
