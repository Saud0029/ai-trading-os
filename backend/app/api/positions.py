from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.position import Position
from app.schemas.position import PositionOut

router = APIRouter(prefix="/positions", tags=["positions"])


@router.get("", response_model=list[PositionOut])
async def list_positions() -> list[Position]:
    async with SessionLocal() as db:
        return list(
            (
                await db.scalars(select(Position).where(Position.mode == settings.MODE))
            ).all()
        )


@router.get("/{symbol}", response_model=PositionOut)
async def get_position(symbol: str) -> Position:
    async with SessionLocal() as db:
        pos = await db.scalar(
            select(Position).where(
                Position.symbol == symbol, Position.mode == settings.MODE
            )
        )
        if pos is None:
            raise HTTPException(status_code=404, detail=f"No open position for {symbol}")
        return pos
