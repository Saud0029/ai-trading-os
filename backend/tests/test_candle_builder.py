from datetime import datetime, timezone
from decimal import Decimal

from app.engine.candle_builder import CandleBuilder, normalize_symbol


def _ts(h: int, m: int) -> datetime:
    return datetime(2024, 1, 1, h, m, 0, tzinfo=timezone.utc)


def test_normalize_btcusdt() -> None:
    assert normalize_symbol("BTCUSDT") == "BTC/USDT"


def test_normalize_ethusdt() -> None:
    assert normalize_symbol("ETHUSDT") == "ETH/USDT"


def test_normalize_unknown_passthrough() -> None:
    assert normalize_symbol("XYZABC") == "XYZABC"


def test_first_tick_no_candle() -> None:
    cb = CandleBuilder()
    assert cb.update("BTCUSDT", 50000.0, _ts(10, 0)) is None


def test_same_minute_no_candle() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    assert cb.update("BTCUSDT", 50100.0, _ts(10, 0)) is None


def test_minute_boundary_closes_candle() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("BTCUSDT", 50200.0, _ts(10, 0))
    candle = cb.update("BTCUSDT", 50300.0, _ts(10, 1))
    assert candle is not None
    assert candle.open == Decimal("50000")
    assert candle.close == Decimal("50200")
    assert candle.high == Decimal("50200")
    assert candle.low == Decimal("50000")


def test_get_candles_after_close() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("BTCUSDT", 50100.0, _ts(10, 1))
    assert len(cb.get_candles("BTC/USDT")) == 1


def test_latest_price() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("BTCUSDT", 50500.0, _ts(10, 0))
    assert cb.latest_price("BTC/USDT") == Decimal("50500")


def test_rolling_history_cap() -> None:
    cb = CandleBuilder()
    for i in range(210):
        minute = i % 60
        hour = i // 60
        cb.update("BTCUSDT", 100.0 + i, datetime(2024, 1, 1, hour, minute, 0, tzinfo=timezone.utc))
    assert len(cb.get_candles("BTC/USDT")) <= 200


def test_stale_tick_discarded() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("BTCUSDT", 50200.0, _ts(10, 0))
    # Close minute 10:00
    cb.update("BTCUSDT", 50300.0, _ts(10, 1))
    # Stale tick from past minute — must be discarded, no candle returned
    result = cb.update("BTCUSDT", 49000.0, _ts(9, 59))
    assert result is None
    # State must still be at minute 10:01 (not corrupted)
    assert cb.latest_price("BTC/USDT") == Decimal("50300")


def test_get_candles_count_zero() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("BTCUSDT", 50100.0, _ts(10, 1))
    assert cb.get_candles("BTC/USDT", count=0) == []


def test_multiple_symbols_isolated() -> None:
    cb = CandleBuilder()
    cb.update("BTCUSDT", 50000.0, _ts(10, 0))
    cb.update("ETHUSDT", 3000.0, _ts(10, 0))
    assert cb.latest_price("BTC/USDT") == Decimal("50000")
    assert cb.latest_price("ETH/USDT") == Decimal("3000")


def test_normalize_unknown_pair_dynamic() -> None:
    # Should normalize dynamically even if not in the static map
    assert normalize_symbol("XRPUSDT") == "XRP/USDT"
    assert normalize_symbol("ADAUSDT") == "ADA/USDT"
