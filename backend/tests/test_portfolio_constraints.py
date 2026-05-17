from decimal import Decimal

from app.portfolio.constraints import (
    CORRELATION_EXPOSURE_LIMIT,
    MAX_PORTFOLIO_RISK_PCT,
    MAX_SECTOR_EXPOSURE_PCT,
    MAX_STRATEGY_ALLOCATION_PCT,
    MAX_SYMBOL_ALLOCATION_PCT,
    PortfolioConstraintInput,
    evaluate_constraints,
    get_sector,
)


def _make_input(**kwargs) -> PortfolioConstraintInput:
    defaults = dict(
        equity=Decimal("10000"),
        open_risk_amount=Decimal("0"),
        symbol_exposure={},
        strategy_allocation={},
        strategy_pnl_series={},
    )
    defaults.update(kwargs)
    return PortfolioConstraintInput(**defaults)


def test_no_violations_clean_portfolio():
    inp = _make_input()
    results = evaluate_constraints(inp)
    assert all(not v.breached for v in results)


def test_portfolio_risk_breach():
    inp = _make_input(open_risk_amount=Decimal("1500"))
    results = evaluate_constraints(inp)
    risk_v = next(v for v in results if v.name == "max_portfolio_risk_pct")
    assert risk_v.breached


def test_portfolio_risk_within_limit():
    inp = _make_input(open_risk_amount=Decimal("500"))
    results = evaluate_constraints(inp)
    risk_v = next(v for v in results if v.name == "max_portfolio_risk_pct")
    assert not risk_v.breached


def test_symbol_allocation_breach():
    inp = _make_input(symbol_exposure={"BTC/USDT": Decimal("4000")})
    results = evaluate_constraints(inp)
    sym_v = next(v for v in results if "BTC/USDT" in v.name)
    assert sym_v.breached


def test_sector_exposure_breach():
    inp = _make_input(symbol_exposure={
        "BTC/USDT": Decimal("2500"),
        "ETH/USDT": Decimal("2500"),
    })
    results = evaluate_constraints(inp)
    sector_v = next(v for v in results if "crypto_large_cap" in v.name)
    assert sector_v.breached


def test_strategy_allocation_breach():
    inp = _make_input(strategy_allocation={"rsi_1": Decimal("6000")})
    results = evaluate_constraints(inp)
    strat_v = next(v for v in results if "rsi_1" in v.name)
    assert strat_v.breached


def test_correlation_skipped_with_one_strategy():
    inp = _make_input(strategy_pnl_series={"s1": [1.0, 2.0, 3.0, 4.0, 5.0]})
    results = evaluate_constraints(inp)
    assert not any(v.name == "correlation_exposure" for v in results)


def test_correlation_breach():
    series = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    inp = _make_input(strategy_pnl_series={"s1": series, "s2": series})
    results = evaluate_constraints(inp)
    corr_v = next((v for v in results if v.name == "correlation_exposure"), None)
    assert corr_v is not None
    assert corr_v.breached


def test_get_sector_known():
    assert get_sector("BTC/USDT") == "crypto_large_cap"
    assert get_sector("BNB/USDT") == "exchange_tokens"
    assert get_sector("SOL/USDT") == "crypto_alt_l1"


def test_get_sector_unknown_returns_misc():
    assert get_sector("DOGE/USDT") == "crypto_misc"
