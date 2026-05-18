from __future__ import annotations
import asyncio
from datetime import datetime, timezone

import ccxt.async_support as ccxt
import structlog

from app.backtest.data.store import write_bars
from app.backtest.schemas import OHLCVBar
from app.core.config import settings

logger = structlog.get_logger(__name__)

_RATE_LIMIT_DELAY = 0.25   # seconds between requests
_MAX_RETRIES = 5
_CANDLES_PER_REQUEST = 1000


async def seed_range(
    symbol: str,
    timeframe: str,
    start: datetime,
    end: datetime,
) -> int:
    """
    Fetch OHLCV data from Binance testnet and write to DB.
    Returns number of bars written.
    """
    exchange = ccxt.binance({
        "apiKey": settings.BINANCE_API_KEY,
        "secret": settings.BINANCE_API_SECRET,
        "options": {"defaultType": "spot"},
    })
    if settings.BINANCE_TESTNET:
        exchange.set_sandbox_mode(True)

    total_written = 0
    since_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)
    ccxt_symbol = symbol.replace("USDT", "/USDT").replace("BTC", "BTC") if "/" not in symbol else symbol
    # Normalize: BTCUSDT -> BTC/USDT
    if "/" not in ccxt_symbol:
        # Try standard normalization: last 4 chars = quote (USDT/BUSD/BTC/ETH)
        for quote in ("USDT", "BUSD", "BTC", "ETH", "BNB"):
            if ccxt_symbol.endswith(quote):
                base = ccxt_symbol[:-len(quote)]
                ccxt_symbol = f"{base}/{quote}"
                break

    try:
        while since_ms < end_ms:
            bars_raw = await _fetch_with_retry(exchange, ccxt_symbol, timeframe, since_ms)
            if not bars_raw:
                break

            bars = []
            for raw in bars_raw:
                ts_ms, o, h, l, c, v = raw
                if ts_ms >= end_ms:
                    break
                bars.append(OHLCVBar(
                    symbol=symbol,
                    timeframe=timeframe,
                    open_time=datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc),
                    open=float(o),
                    high=float(h),
                    low=float(l),
                    close=float(c),
                    volume=float(v),
                    source="binance_testnet",
                    is_partial=False,
                ))

            if not bars:
                break

            logger.info("[BACKTEST] Bars fetched", symbol=symbol, timeframe=timeframe, count=len(bars))
            await write_bars(bars)
            logger.info("[BACKTEST] Bars written", symbol=symbol, timeframe=timeframe, count=len(bars))
            total_written += len(bars)
            since_ms = int(bars[-1].open_time.timestamp() * 1000) + 1
            await asyncio.sleep(_RATE_LIMIT_DELAY)
    finally:
        await exchange.close()

    logger.info("[BACKTEST] Seeding complete", symbol=symbol, timeframe=timeframe, total_bars=total_written)
    return total_written


async def _fetch_with_retry(
    exchange: ccxt.Exchange,
    symbol: str,
    timeframe: str,
    since_ms: int,
) -> list:
    for attempt in range(_MAX_RETRIES):
        try:
            return await exchange.fetch_ohlcv(symbol, timeframe, since=since_ms, limit=_CANDLES_PER_REQUEST)
        except Exception as exc:
            if attempt == _MAX_RETRIES - 1:
                raise
            wait = 2 ** attempt
            logger.warning("seeder retry", attempt=attempt + 1, max_retries=_MAX_RETRIES, error=str(exc), wait_seconds=wait)
            await asyncio.sleep(wait)
    return []
