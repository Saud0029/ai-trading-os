"""Redis channel constants for AI agent pub/sub."""


class AIChannel:
    MARKET_CONDITIONS = "ai:market_conditions"
    SIGNALS = "ai:signals"
    RISK_APPROVED = "ai:risk_approved"
    RISK_REJECTED = "ai:risk_rejected"
    TRADE_OUTCOMES = "ai:trade_outcomes"
    AGENT_EVENTS = "ai:agent_events"
    AGENT_STATUS = "ai:agent_status"
