import uuid

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.declarative_base import Base
from app.models.base import TimestampMixin


class StrategyInstance(Base, TimestampMixin):
    __tablename__ = "strategy_instances"

    id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    strategy_id: Mapped[str] = mapped_column(
        String(120), nullable=False, unique=True, index=True
    )
    impl: Mapped[str] = mapped_column(String(50), nullable=False)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    state: Mapped[str] = mapped_column(String(20), nullable=False, default="stopped")
    config_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    mode: Mapped[str] = mapped_column(String(10), nullable=False, default="paper")
