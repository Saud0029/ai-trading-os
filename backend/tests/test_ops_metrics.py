from datetime import datetime, UTC

from app.ops.metrics import collect_system_metrics
from app.ops.schemas import SystemMetrics


def test_collect_returns_system_metrics():
    m = collect_system_metrics()
    assert isinstance(m, SystemMetrics)


def test_cpu_percent_in_valid_range():
    m = collect_system_metrics()
    assert 0.0 <= m.cpu_percent <= 100.0


def test_memory_values_consistent():
    m = collect_system_metrics()
    assert 0.0 <= m.memory_percent <= 100.0
    assert m.memory_used_mb > 0
    assert m.memory_total_mb > 0
    assert m.memory_used_mb <= m.memory_total_mb


def test_disk_values_consistent():
    m = collect_system_metrics()
    assert 0.0 <= m.disk_percent <= 100.0
    assert m.disk_used_gb >= 0
    assert m.disk_total_gb > 0
    assert m.disk_used_gb <= m.disk_total_gb


def test_timestamp_is_recent():
    m = collect_system_metrics()
    age_seconds = (datetime.now(UTC) - m.timestamp).total_seconds()
    assert age_seconds < 5
