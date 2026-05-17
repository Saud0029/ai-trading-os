"""Redis channel constants for integration pub/sub."""


class IntegrationChannel:
    MARKET_TICK = "integration:market_tick"
    TRADINGVIEW_ALERT = "integration:tradingview_alert"
    TELEGRAM_COMMAND = "integration:telegram_command"
    CONNECTION_STATUS = "integration:connection_status"
    INTEGRATION_EVENTS = "integration:events"
