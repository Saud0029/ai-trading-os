from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AI Trading OS"
    VERSION: str = "0.1.0"
    MODE: Literal["paper", "live", "backtest"] = "paper"
    DEBUG: bool = False
    ENVIRONMENT: Literal["dev", "staging", "prod"] = "dev"

    DATABASE_URL: str = "postgresql://trading:trading@localhost:5432/trading"
    REDIS_URL: str = "redis://localhost:6379"

    BINANCE_API_KEY: str = ""
    BINANCE_API_SECRET: str = ""
    BINANCE_TESTNET: bool = True

    AI_API_KEY: str = ""
    AI_MODEL: str = "claude-sonnet-4-6"

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""

    TRADINGVIEW_WEBHOOK_SECRET: str = ""

    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]


settings = Settings()
