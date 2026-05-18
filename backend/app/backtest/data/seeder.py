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
    Fetch OHLCV data and write to DB. Returns number of bars written.

    Primary source: Binance testnet (when BINANCE_TESTNET=True).
    Automatic fallback: public Binance mainnet for historical candles
    that testnet does not carry (testnet only holds recent data).
    Fallback is read-only market data — live trading/testnet behaviour
    is entirely unaffected.
    """
    ccxt_symbol = _normalize_symbol(symbol)
    since_ms = int(start.timestamp() * 1000)
    end_ms = int(end.timestamp() * 1000)
    use_testnet = settings.BINANCE_TESTNET

    exchange = ccxt.binance({
        "apiKey": settings.BINANCE_API_KEY,
        "secret": settings.BINANCE_API_SECRET,
        "options": {"defaultType": "spot"},
    })
    if use_testnet:
        exchange.set_sandbox_mode(True)

    # active_exchange may switch to public mainnet if testnet has no history
    active_exchange = exchange
    fallback_exchange: ccxt.Exchange | None = None
    source = "binance_testnet" if use_testnet else "binance_mainnet"

    logger.info(
        "[BACKTEST] Seeder starting",
        symbol=ccxt_symbol,
        timeframe=timeframe,
        since_ms=since_ms,
        end_ms=end_ms,
        testnet=use_testnet,
    )

    total_written = 0

    try:
        while since_ms < end_ms:
            logger.info(
                "[BACKTEST] Fetching batch",
                symbol=ccxt_symbol,
                timeframe=timeframe,
                since=since_ms,
                limit=_CANDLES_PER_REQUEST,
            )
            bars_raw = await _fetch_with_retry(active_exchange, ccxt_symbol, timeframe, since_ms)

            # Testnet ignores the `since` parameter and returns only recent candles.
            # Detect this by checking whether any returned bar actually falls within
            # the requested window — if none do, the data is useless and we must
            # fall back to the public mainnet endpoint (read-only market data).
            if use_testnet and active_exchange is exchange:
                in_window = [r for r in bars_raw if r[0] < end_ms] if bars_raw else []
                if not in_window:
                    logger.info(
                        "[BACKTEST] Switching to public Binance historical endpoint",
                        initial_exchange="binance_testnet",
                        fallback_exchange="binance_mainnet",
                        symbol=ccxt_symbol,
                        timeframe=timeframe,
                        since_ms=since_ms,
                        testnet_returned=len(bars_raw),
                    )
                    fallback_exchange = ccxt.binance({"options": {"defaultType": "spot"}})
                    active_exchange = fallback_exchange
                    source = "binance_mainnet"
                    bars_raw = await _fetch_with_retry(active_exchange, ccxt_symbol, timeframe, since_ms)
                    logger.info(
                        "[BACKTEST] Fallback returned candles",
                        count=len(bars_raw),
                        symbol=ccxt_symbol,
                        timeframe=timeframe,
                    )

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
                    source=source,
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
        if fallback_exchange is not None:
            await fallback_exchange.close()

    logger.info("[BACKTEST] Seeding complete", symbol=symbol, timeframe=timeframe, total_bars=total_written)
    return total_written


def _normalize_symbol(symbol: str) -> str:
    """Convert Binance-style symbol to ccxt format: BTCUSDT -> BTC/USDT."""
    if "/" in symbol:
        return symbol
    for quote in ("USDT", "BUSD", "BTC", "ETH", "BNB"):
        if symbol.endswith(quote):
            base = symbol[: -len(quote)]
            return f"{base}/{quote}"
    return symbol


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
