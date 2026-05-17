from __future__ import annotations

import uuid
from collections import deque
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Callable

from app.ops.schemas import Alert, AlertSeverity, SystemMetrics


@dataclass
class AlertRule:
    name: str
    severity: AlertSeverity
    title: str
    source: str
    check: Callable[[SystemMetrics], tuple[bool, str]]


RULES: list[AlertRule] = [
    AlertRule(
        name="high_cpu",
        severity=AlertSeverity.WARNING,
        title="High CPU Usage",
        source="system",
        check=lambda m: (m.cpu_percent > 80, f"CPU at {m.cpu_percent:.1f}%"),
    ),
    AlertRule(
        name="critical_cpu",
        severity=AlertSeverity.CRITICAL,
        title="Critical CPU Usage",
        source="system",
        check=lambda m: (m.cpu_percent > 95, f"CPU at {m.cpu_percent:.1f}%"),
    ),
    AlertRule(
        name="high_memory",
        severity=AlertSeverity.WARNING,
        title="High Memory Usage",
        source="system",
        check=lambda m: (m.memory_percent > 85, f"Memory at {m.memory_percent:.1f}%"),
    ),
    AlertRule(
        name="critical_memory",
        severity=AlertSeverity.CRITICAL,
        title="Critical Memory Usage",
        source="system",
        check=lambda m: (m.memory_percent > 95, f"Memory at {m.memory_percent:.1f}%"),
    ),
    AlertRule(
        name="high_disk",
        severity=AlertSeverity.CRITICAL,
        title="High Disk Usage",
        source="system",
        check=lambda m: (m.disk_percent > 90, f"Disk at {m.disk_percent:.1f}%"),
    ),
    AlertRule(
        name="disk_warning",
        severity=AlertSeverity.WARNING,
        title="Disk Space Warning",
        source="system",
        check=lambda m: (m.disk_percent > 75, f"Disk at {m.disk_percent:.1f}%"),
    ),
]


class AlertStore:
    def __init__(self) -> None:
        self._active: dict[str, Alert] = {}
        self._history: deque[Alert] = deque(maxlen=200)

    def evaluate(self, metrics: SystemMetrics) -> None:
        for rule in RULES:
            triggered, message = rule.check(metrics)
            if triggered:
                if rule.name not in self._active:
                    alert = Alert(
                        id=str(uuid.uuid4()),
                        severity=rule.severity,
                        title=rule.title,
                        message=message,
                        source=rule.source,
                        fired_at=datetime.now(UTC),
                    )
                    self._active[rule.name] = alert
                    self._history.append(alert)
            else:
                if rule.name in self._active:
                    resolved = self._active.pop(rule.name)
                    resolved.resolved_at = datetime.now(UTC)
                    self._history.append(resolved)

    def get_active(self) -> list[Alert]:
        return list(self._active.values())

    def acknowledge(self, alert_id: str) -> bool:
        for alert in self._active.values():
            if alert.id == alert_id:
                alert.acknowledged = True
                return True
        return False


alert_store = AlertStore()
