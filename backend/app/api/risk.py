from decimal import Decimal

from fastapi import APIRouter
from sqlalchemy import select

from app.core.config import settings
from app.core.database import SessionLocal
from app.engine.account import get_balance, get_daily_pnl
from app.engine.risk import (
    MAX_DAILY_LOSS,
    MAX_PORTFOLIO_EXPOSURE,
    MAX_RISK_PER_TRADE,
    MAX_SIMULTANEOUS_TRADES,
    MAX_SYMBOL_EXPOSURE,
    WARNING_THRESHOLD,
    portfolio_risk_calculator,
)
from app.models.position import Position
from app.models.trade import Trade
from app.schemas.risk import RiskConfigOut, RiskSnapshotOut

router = APIRouter(prefix="/risk", tags=["risk"])


@router.get("/snapshot", response_model=RiskSnapshotOut)
async def get_risk_snapshot() -> RiskSnapshotOut:
    async with SessionLocal() as db:
        open_trades = list(
            (
                await db.scalars(
                    select(Trade).where(Trade.status == "open", Trade.mode == settings.MODE)
                )
            ).all()
        )
        positions = list(
            (await db.scalars(select(Position).where(Position.mode == settings.MODE))).all()
        )

    balance = await get_balance()
    daily_pnl = await get_daily_pnl()
    unrealized_pnl = sum((p.unrealized_pnl for p in positions), Decimal("0"))

    snapshot = portfolio_risk_calculator.compute_snapshot(
        account_balance=balance,
        unrealized_pnl=unrealized_pnl,
        daily_pnl=daily_pnl,
        open_trades=open_trades,
        positions=positions,
    )

    return RiskSnapshotOut(
        risk_score=snapshot.risk_score,
        risk_level=snapshot.risk_level,
        daily_pnl=snapshot.daily_pnl,
        daily_loss_pct=snapshot.daily_loss_pct,
        daily_limit_used_pct=snapshot.daily_limit_used_pct,
        open_trade_count=snapshot.open_trade_count,
        max_simultaneous_trades=snapshot.max_simultaneous_trades,
        open_risk_amount=snapshot.open_risk_amount,
        open_risk_pct=snapshot.open_risk_pct,
        total_exposure=snapshot.total_exposure,
        total_exposure_pct=snapshot.total_exposure_pct,
        symbol_exposure=snapshot.symbol_exposure,
        strategy_trade_counts=snapshot.strategy_trade_counts,
        warnings=snapshot.warnings,
        alerts=snapshot.alerts,
        computed_at=snapshot.computed_at,
    )


@router.get("/config", response_model=RiskConfigOut)
async def get_risk_config() -> RiskConfigOut:
    return RiskConfigOut(
        max_risk_per_trade_pct=MAX_RISK_PER_TRADE,
        max_daily_loss_pct=MAX_DAILY_LOSS,
        max_simultaneous_trades=MAX_SIMULTANEOUS_TRADES,
        max_portfolio_exposure_pct=MAX_PORTFOLIO_EXPOSURE,
        max_symbol_exposure_pct=MAX_SYMBOL_EXPOSURE,
        warning_threshold_pct=WARNING_THRESHOLD,
    )
