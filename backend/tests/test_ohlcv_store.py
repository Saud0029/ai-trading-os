"""Tests for OHLCV store — gap detection and timeframe utilities (no DB)."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from app.backtest.data.store import DateRange, _timeframe_to_seconds


class TestTimeframeToSeconds:
    def test_1m(self):
        assert _timeframe_to_seconds("1m") == 60

    def test_5m(self):
        assert _timeframe_to_seconds("5m") == 300

    def test_1h(self):
        assert _timeframe_to_seconds("1h") == 3600

    def test_4h(self):
        assert _timeframe_to_seconds("4h") == 14400

    def test_1d(self):
        assert _timeframe_to_seconds("1d") == 86400

    def test_unknown_defaults_to_1h(self):
        assert _timeframe_to_seconds("unknown") == 3600


class TestDateRange:
    def test_date_range_fields(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 1, 2, tzinfo=timezone.utc)
        dr = DateRange(start=start, end=end)
        assert dr.start == start
        assert dr.end == end
