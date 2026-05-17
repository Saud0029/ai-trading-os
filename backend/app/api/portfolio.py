from fastapi import APIRouter, Query

from app.portfolio.manager import portfolio_manager
from app.portfolio.time_windows import TimeWindow
from app.schemas.portfolio import (
    DrawdownReport,
    ExposureReport,
    PerformanceAnalytics,
    PortfolioOverview,
    StrategyAllocation,
    StrategyComparison,
    TradeStatistics,
)

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


@router.get("/overview", response_model=PortfolioOverview)
async def get_overview(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> PortfolioOverview:
    return await portfolio_manager.get_overview(window)


@router.get("/analytics", response_model=PerformanceAnalytics)
async def get_analytics(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> PerformanceAnalytics:
    return await portfolio_manager.get_analytics(window)


@router.get("/drawdown", response_model=DrawdownReport)
async def get_drawdown(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> DrawdownReport:
    return await portfolio_manager.get_drawdown_report(window)


@router.get("/allocation", response_model=list[StrategyAllocation])
async def get_allocation() -> list[StrategyAllocation]:
    return await portfolio_manager.get_allocation()


@router.get("/strategies/comparison", response_model=list[StrategyComparison])
async def get_strategy_comparison(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> list[StrategyComparison]:
    return await portfolio_manager.get_strategy_comparison(window)


@router.get("/stats", response_model=TradeStatistics)
async def get_stats(
    window: TimeWindow = Query(default=TimeWindow.ALL),
) -> TradeStatistics:
    return await portfolio_manager.get_stats(window)


@router.get("/exposure", response_model=ExposureReport)
async def get_exposure() -> ExposureReport:
    return await portfolio_manager.get_exposure_report()
