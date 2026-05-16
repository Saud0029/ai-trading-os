import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import desc, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.trade import Trade
from app.schemas.trade import TradeClose, TradeOpen, TradeOut
from app.services.trading_service import trading_service

router = APIRouter(prefix="/trades", tags=["trades"])


@router.post("", response_model=TradeOut, status_code=201)
async def open_trade(req: TradeOpen) -> Trade:
    try:
        return await trading_service.open_trade(req)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{trade_id}/close", response_model=TradeOut)
async def close_trade(trade_id: uuid.UUID, body: TradeClose) -> Trade:
    try:
        return await trading_service.close_trade(trade_id, body.exit_price)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("", response_model=list[TradeOut])
async def list_trades(
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    status: Optional[str] = Query(None),
) -> list[Trade]:
    async with SessionLocal() as db:
        q = (
            select(Trade)
            .where(Trade.mode == settings.MODE)
            .order_by(desc(Trade.created_at))
            .offset(offset)
            .limit(limit)
        )
        if status:
            q = q.where(Trade.status == status)
        return list((await db.scalars(q)).all())


@router.get("/{trade_id}", response_model=TradeOut)
async def get_trade(trade_id: uuid.UUID) -> Trade:
    async with SessionLocal() as db:
        trade = await db.get(Trade, trade_id)
        if trade is None:
            raise HTTPException(status_code=404, detail="Trade not found")
        return trade
