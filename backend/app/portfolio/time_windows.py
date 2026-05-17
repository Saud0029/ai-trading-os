from datetime import datetime, timedelta, timezone
from enum import Enum


class TimeWindow(str, Enum):
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    ALL = "all"


def window_cutoff(window: TimeWindow) -> datetime:
    now = datetime.now(timezone.utc)
    if window == TimeWindow.DAILY:
        return now.replace(hour=0, minute=0, second=0, microsecond=0)
    if window == TimeWindow.WEEKLY:
        days_since_monday = now.weekday()
        monday = now - timedelta(days=days_since_monday)
        return monday.replace(hour=0, minute=0, second=0, microsecond=0)
    if window == TimeWindow.MONTHLY:
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return datetime(1970, 1, 1, tzinfo=timezone.utc)
