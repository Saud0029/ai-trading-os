from datetime import datetime, UTC

from app.ops.alerts import AlertStore
from app.ops.schemas import AlertSeverity, SystemMetrics


def _metrics(**overrides) -> SystemMetrics:
    base = dict(
        cpu_percent=10.0,
        memory_percent=50.0,
        memory_used_mb=4096.0,
        memory_total_mb=8192.0,
        disk_percent=30.0,
        disk_used_gb=50.0,
        disk_total_gb=200.0,
        timestamp=datetime.now(UTC),
    )
    base.update(overrides)
    return SystemMetrics(**base)


def test_no_alerts_under_normal_load():
    store = AlertStore()
    store.evaluate(_metrics())
    assert store.get_active() == []


def test_fires_warning_on_high_cpu():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    titles = [a.title for a in store.get_active()]
    assert "High CPU Usage" in titles


def test_fires_critical_on_very_high_cpu():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=97.0))
    sevs = [a.severity for a in store.get_active()]
    assert AlertSeverity.CRITICAL in sevs


def test_fires_warning_on_high_memory():
    store = AlertStore()
    store.evaluate(_metrics(memory_percent=90.0))
    titles = [a.title for a in store.get_active()]
    assert "High Memory Usage" in titles


def test_fires_critical_on_high_disk():
    store = AlertStore()
    store.evaluate(_metrics(disk_percent=92.0))
    titles = [a.title for a in store.get_active()]
    assert "High Disk Usage" in titles


def test_alert_resolves_when_condition_clears():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    assert any(a.title == "High CPU Usage" for a in store.get_active())
    store.evaluate(_metrics(cpu_percent=10.0))
    assert not any(a.title == "High CPU Usage" for a in store.get_active())


def test_duplicate_rule_does_not_create_duplicate_alert():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    store.evaluate(_metrics(cpu_percent=85.0))
    high_cpu = [a for a in store.get_active() if a.title == "High CPU Usage"]
    assert len(high_cpu) == 1


def test_acknowledge_sets_flag():
    store = AlertStore()
    store.evaluate(_metrics(cpu_percent=85.0))
    alerts = store.get_active()
    assert len(alerts) > 0
    alert_id = alerts[0].id
    assert store.acknowledge(alert_id) is True
    ack = next(a for a in store.get_active() if a.id == alert_id)
    assert ack.acknowledged is True


def test_acknowledge_returns_false_for_unknown_id():
    store = AlertStore()
    assert store.acknowledge("nonexistent-id") is False
