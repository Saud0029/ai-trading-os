from decimal import Decimal

from app.core.redis import get_redis

_ACCOUNT_KEY = "trading:account"
DEFAULT_BALANCE = Decimal("10000")


async def get_balance() -> Decimal:
    redis = await get_redis()
    raw = await redis.hget(_ACCOUNT_KEY, "balance")
    return Decimal(raw) if raw else DEFAULT_BALANCE


async def set_balance(balance: Decimal) -> None:
    redis = await get_redis()
    await redis.hset(_ACCOUNT_KEY, "balance", str(balance))


async def get_daily_pnl() -> Decimal:
    redis = await get_redis()
    raw = await redis.hget(_ACCOUNT_KEY, "daily_pnl")
    return Decimal(raw) if raw else Decimal("0")


async def update_daily_pnl(delta: Decimal) -> Decimal:
    redis = await get_redis()
    current = await get_daily_pnl()
    new_val = current + delta
    await redis.hset(_ACCOUNT_KEY, "daily_pnl", str(new_val))
    return new_val


async def reset_daily_pnl() -> None:
    redis = await get_redis()
    await redis.hset(_ACCOUNT_KEY, "daily_pnl", "0")
