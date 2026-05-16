from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AgentStatus(BaseModel):
    agent_name: str
    state: Literal["starting", "running", "degraded", "stopped"]
    last_heartbeat: datetime
    last_event_type: str | None
    events_processed: int
    errors: int
    restart_count: int
    heartbeat_age_seconds: float  # computed at call time
