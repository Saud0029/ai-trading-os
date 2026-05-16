from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AgentEvent(BaseModel):
    event_id: str
    agent_name: str
    event_type: str
    payload: dict[str, Any]
    correlation_id: str
    timestamp: datetime
