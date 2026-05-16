from fastapi import APIRouter, Query

from app.schemas.pnl import PnLHistoryResponse, PnLSummary
from app.services.trading_service import trading_service

router = APIRouter(prefix="/pnl", tags=["pnl"])


@router.get("/summary", response_model=PnLSummary)
async def pnl_summary() -> PnLSummary:
    return await trading_service.get_pnl_summary()


@router.get("/history", response_model=PnLHistoryResponse)
async def pnl_history(days: int = Query(default=30, ge=1, le=365)) -> PnLHistoryResponse:
    return await trading_service.get_pnl_history(days=days)
