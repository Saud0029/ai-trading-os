from __future__ import annotations

from collections import deque
from typing import Any

_buffer: deque[dict[str, Any]] = deque(maxlen=500)


def log_buffer_processor(logger: Any, method: str, event_dict: dict[str, Any]) -> dict[str, Any]:
    """structlog processor that copies each log event into the ring buffer."""
    _buffer.append(
        {
            "timestamp": event_dict.get("timestamp", ""),
            "level": event_dict.get("log_level", method),
            "logger": event_dict.get("logger", str(logger)),
            "message": event_dict.get("event", ""),
            "extra": {
                k: v
                for k, v in event_dict.items()
                if k not in ("log_level", "event", "timestamp")
            },
        }
    )
    return event_dict


def get_recent_logs(limit: int = 100, level: str | None = None) -> list[dict[str, Any]]:
    entries = list(_buffer)
    if level:
        entries = [e for e in entries if e.get("level", "").lower() == level.lower()]
    return entries[-limit:]


def get_buffer_size() -> int:
    return len(_buffer)


def get_buffer_capacity() -> int:
    return _buffer.maxlen or 500


def clear_buffer() -> None:
    _buffer.clear()
