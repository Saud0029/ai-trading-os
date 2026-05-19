from fastapi import APIRouter

from app.api.ai import router as ai_router
from app.api.backtest import router as backtest_router
from app.api.health import router as health_router
from app.api.integrations import router as integrations_router
from app.api.ops import router as ops_router
from app.api.pnl import router as pnl_router
from app.api.portfolio import router as portfolio_router
from app.api.positions import router as positions_router
from app.api.risk import router as risk_router
from app.api.strategies import router as strategies_router
from app.api.trades import router as trades_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(trades_router)
api_router.include_router(positions_router)
api_router.include_router(pnl_router)
api_router.include_router(portfolio_router)
api_router.include_router(strategies_router)
api_router.include_router(risk_router)
api_router.include_router(ai_router)
api_router.include_router(integrations_router)
api_router.include_router(ops_router)
api_router.include_router(backtest_router)
