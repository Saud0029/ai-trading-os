from dataclasses import dataclass
from decimal import Decimal

from app.schemas.portfolio import ConstraintViolation

MAX_PORTFOLIO_RISK_PCT = 0.10
MAX_SECTOR_EXPOSURE_PCT = 0.40
MAX_STRATEGY_ALLOCATION_PCT = 0.50
MAX_SYMBOL_ALLOCATION_PCT = 0.30
CORRELATION_EXPOSURE_LIMIT = 0.70

SECTOR_MAP: dict[str, str] = {
    "BTC/USDT": "crypto_large_cap", "BTC/USD": "crypto_large_cap",
    "ETH/USDT": "crypto_large_cap", "ETH/USD": "crypto_large_cap",
    "BNB/USDT": "exchange_tokens",  "BNB/USD": "exchange_tokens",
    "SOL/USDT": "crypto_alt_l1",    "SOL/USD": "crypto_alt_l1",
    "AVAX/USDT": "crypto_alt_l1",
    "ADA/USDT": "crypto_alt", "XRP/USDT": "crypto_alt",
    "DOT/USDT": "crypto_alt", "MATIC/USDT": "crypto_alt",
}


def get_sector(symbol: str) -> str:
    return SECTOR_MAP.get(symbol, "crypto_misc")


@dataclass
class PortfolioConstraintInput:
    equity: Decimal
    open_risk_amount: Decimal
    symbol_exposure: dict[str, Decimal]
    strategy_allocation: dict[str, Decimal]
    strategy_pnl_series: dict[str, list[float]]


def evaluate_constraints(data: PortfolioConstraintInput) -> list[ConstraintViolation]:
    violations: list[ConstraintViolation] = []
    safe_equity = float(data.equity) if data.equity > 0 else 1.0

    portfolio_risk_pct = float(data.open_risk_amount) / safe_equity
    violations.append(ConstraintViolation(
        name="max_portfolio_risk_pct",
        current_value=round(portfolio_risk_pct, 4),
        limit=MAX_PORTFOLIO_RISK_PCT,
        breached=portfolio_risk_pct > MAX_PORTFOLIO_RISK_PCT,
        description=f"Open risk {portfolio_risk_pct:.1%} vs limit {MAX_PORTFOLIO_RISK_PCT:.0%}",
    ))

    for symbol, val in data.symbol_exposure.items():
        sym_pct = float(val) / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_symbol_allocation_{symbol}",
            current_value=round(sym_pct, 4),
            limit=MAX_SYMBOL_ALLOCATION_PCT,
            breached=sym_pct > MAX_SYMBOL_ALLOCATION_PCT,
            description=f"{symbol} {sym_pct:.1%} vs limit {MAX_SYMBOL_ALLOCATION_PCT:.0%}",
        ))

    sector_totals: dict[str, float] = {}
    for symbol, val in data.symbol_exposure.items():
        sector = get_sector(symbol)
        sector_totals[sector] = sector_totals.get(sector, 0.0) + float(val)
    for sector, total in sector_totals.items():
        sector_pct = total / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_sector_exposure_{sector}",
            current_value=round(sector_pct, 4),
            limit=MAX_SECTOR_EXPOSURE_PCT,
            breached=sector_pct > MAX_SECTOR_EXPOSURE_PCT,
            description=f"{sector} {sector_pct:.1%} vs limit {MAX_SECTOR_EXPOSURE_PCT:.0%}",
        ))

    for strategy_id, val in data.strategy_allocation.items():
        strat_pct = float(val) / safe_equity
        violations.append(ConstraintViolation(
            name=f"max_strategy_allocation_{strategy_id}",
            current_value=round(strat_pct, 4),
            limit=MAX_STRATEGY_ALLOCATION_PCT,
            breached=strat_pct > MAX_STRATEGY_ALLOCATION_PCT,
            description=f"Strategy {strategy_id} {strat_pct:.1%} vs limit {MAX_STRATEGY_ALLOCATION_PCT:.0%}",
        ))

    series = {sid: s for sid, s in data.strategy_pnl_series.items() if len(s) >= 5}
    if len(series) >= 2:
        corr = _avg_pairwise_correlation(list(series.values()))
        violations.append(ConstraintViolation(
            name="correlation_exposure",
            current_value=round(corr, 4),
            limit=CORRELATION_EXPOSURE_LIMIT,
            breached=corr > CORRELATION_EXPOSURE_LIMIT,
            description=f"Avg strategy correlation {corr:.2f} vs limit {CORRELATION_EXPOSURE_LIMIT:.2f}",
        ))

    return violations


def _avg_pairwise_correlation(series: list[list[float]]) -> float:
    n = len(series)
    total, count = 0.0, 0
    for i in range(n):
        for j in range(i + 1, n):
            c = _pearson(series[i], series[j])
            if c is not None:
                total += abs(c)
                count += 1
    return total / count if count > 0 else 0.0


def _pearson(a: list[float], b: list[float]) -> float | None:
    length = min(len(a), len(b))
    if length < 2:
        return None
    a_t, b_t = a[-length:], b[-length:]
    mean_a = sum(a_t) / length
    mean_b = sum(b_t) / length
    num = sum((a_t[i] - mean_a) * (b_t[i] - mean_b) for i in range(length))
    den_a = sum((x - mean_a) ** 2 for x in a_t) ** 0.5
    den_b = sum((x - mean_b) ** 2 for x in b_t) ** 0.5
    if den_a == 0 or den_b == 0:
        return None
    return num / (den_a * den_b)
