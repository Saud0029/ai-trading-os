from dataclasses import dataclass
from decimal import Decimal

from app.schemas.portfolio import StrategyAllocation


@dataclass
class AllocationInput:
    strategy_id: str
    strategy_name: str
    position_value: Decimal
    open_risk: Decimal
    open_trade_count: int


def compute_allocation(
    inputs: list[AllocationInput],
    equity: Decimal,
) -> list[StrategyAllocation]:
    safe_equity = float(equity) if equity > 0 else 1.0
    result = [
        StrategyAllocation(
            strategy_id=inp.strategy_id,
            strategy_name=inp.strategy_name,
            position_value=inp.position_value,
            open_risk=inp.open_risk,
            pct_of_equity=round(float(inp.position_value) / safe_equity, 4),
            open_trade_count=inp.open_trade_count,
        )
        for inp in inputs
    ]
    return sorted(result, key=lambda x: x.position_value, reverse=True)
