from typing import Any

from fastapi import APIRouter, HTTPException, Response

from app.schemas.strategy import StrategyCreateRequest, StrategyOut, StrategySignalOut
from app.services.strategy_service import strategy_service

router = APIRouter(prefix="/strategies", tags=["strategies"])


@router.get("/available", response_model=list[str])
async def get_available() -> list[str]:
    return strategy_service.get_available()


@router.get("/leaderboard", response_model=list[dict])
async def get_leaderboard() -> list[dict[str, Any]]:
    return strategy_service.leaderboard()


@router.get("", response_model=list[dict])
async def list_strategies() -> list[dict[str, Any]]:
    return strategy_service.list_strategies()


@router.post("", response_model=dict, status_code=201)
async def create_strategy(req: StrategyCreateRequest) -> dict[str, Any]:
    try:
        return await strategy_service.create_strategy(req)
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/{strategy_id}", response_model=dict)
async def get_strategy(strategy_id: str) -> dict[str, Any]:
    try:
        return strategy_service.manager.get(strategy_id).get_metrics()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{strategy_id}/stop", response_model=dict)
async def stop_strategy(strategy_id: str) -> dict[str, Any]:
    try:
        return await strategy_service.stop_strategy(strategy_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{strategy_id}/pause", response_model=dict)
async def pause_strategy(strategy_id: str) -> dict[str, Any]:
    try:
        return await strategy_service.pause_strategy(strategy_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{strategy_id}/resume", response_model=dict)
async def resume_strategy(strategy_id: str) -> dict[str, Any]:
    try:
        return await strategy_service.resume_strategy(strategy_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{strategy_id}", status_code=204)
async def remove_strategy(strategy_id: str) -> Response:
    try:
        await strategy_service.remove_strategy(strategy_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    return Response(status_code=204)


@router.post("/{strategy_id}/analyze", response_model=StrategySignalOut)
async def analyze_strategy(strategy_id: str) -> StrategySignalOut:
    try:
        return await strategy_service.analyze_strategy(strategy_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
