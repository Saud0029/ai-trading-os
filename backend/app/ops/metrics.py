from __future__ import annotations

from datetime import datetime, UTC

import psutil
from prometheus_client import Gauge

from app.ops.schemas import SystemMetrics

_cpu_gauge = Gauge("trading_os_cpu_percent", "CPU usage percentage")
_mem_gauge = Gauge("trading_os_memory_percent", "Memory usage percentage")
_disk_gauge = Gauge("trading_os_disk_percent", "Disk usage percentage")
_mem_used_gauge = Gauge("trading_os_memory_used_mb", "Memory used MB")
_mem_total_gauge = Gauge("trading_os_memory_total_mb", "Memory total MB")


def collect_system_metrics() -> SystemMetrics:
    mem = psutil.virtual_memory()
    disk = psutil.disk_usage("/")
    cpu = psutil.cpu_percent(interval=0.1)

    return SystemMetrics(
        cpu_percent=cpu,
        memory_percent=mem.percent,
        memory_used_mb=round(mem.used / 1024 / 1024, 1),
        memory_total_mb=round(mem.total / 1024 / 1024, 1),
        disk_percent=disk.percent,
        disk_used_gb=round(disk.used / 1024 / 1024 / 1024, 2),
        disk_total_gb=round(disk.total / 1024 / 1024 / 1024, 2),
        timestamp=datetime.now(UTC),
    )


def update_prometheus_gauges(m: SystemMetrics) -> None:
    _cpu_gauge.set(m.cpu_percent)
    _mem_gauge.set(m.memory_percent)
    _disk_gauge.set(m.disk_percent)
    _mem_used_gauge.set(m.memory_used_mb)
    _mem_total_gauge.set(m.memory_total_mb)
