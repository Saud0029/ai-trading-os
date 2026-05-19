from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.core.config import settings
from app.models.declarative_base import Base  # re-exported for backwards compat

_async_url = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+asyncpg://"
).replace("postgres://", "postgresql+asyncpg://")

engine = create_async_engine(
    _async_url,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=1800,
    pool_timeout=30,
    connect_args={
        "command_timeout": 60,
        "server_settings": {
            "statement_timeout": "10000",
        },
    },
)

SessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncSession:  # type: ignore[return]
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    """Validate that Alembic migrations have been applied.

    Checks that agent_events exists (created by migration 0002).
    Fails fast with a clear message if migrations have not been run.
    """
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT to_regclass('agent_events')"))
        table_name = result.scalar()
        if table_name is None:
            raise RuntimeError(
                "Database schema not initialized. "
                "Run: alembic upgrade head"
            )


__all__ = ["Base", "engine", "SessionLocal", "get_db", "init_db"]
