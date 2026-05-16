from fastapi import APIRouter

from app.schemas.pnl import PnLSummary
from app.services.trading_service import trading_service

router = APIRouter(prefix="/pnl", tags=["pnl"])


@router.get("/summary", response_model=PnLSummary)
async def pnl_summary() -> PnLSummary:
    return await trading_service.get_pnl_summary()
