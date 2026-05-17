from app.portfolio.analytics import (
    calmar_ratio,
    cagr,
    expectancy,
    max_drawdown_pct,
    profit_factor,
    recovery_factor,
    sharpe_ratio,
    sortino_ratio,
)


def test_sharpe_needs_at_least_2_points():
    assert sharpe_ratio([100.0]) is None
    assert sharpe_ratio([]) is None


def test_sharpe_flat_curve_returns_none():
    assert sharpe_ratio([100.0, 100.0, 100.0]) is None


def test_sharpe_growing_curve_positive():
    curve = [100.0 + i for i in range(20)]
    result = sharpe_ratio(curve)
    assert result is not None
    assert result > 0


def test_sortino_needs_downside():
    curve = [100.0, 101.0, 102.0, 103.0]
    assert sortino_ratio(curve) is None


def test_sortino_with_losses():
    curve = [100.0, 105.0, 98.0, 103.0, 97.0, 102.0]
    result = sortino_ratio(curve)
    assert result is not None


def test_max_drawdown_empty():
    assert max_drawdown_pct([]) == 0.0


def test_max_drawdown_monotone_up():
    assert max_drawdown_pct([100.0, 110.0, 120.0]) == 0.0


def test_max_drawdown_known_peak_trough():
    result = max_drawdown_pct([100.0, 120.0, 90.0])
    assert abs(result - 0.25) < 0.001


def test_cagr_needs_2_days():
    assert cagr([100.0, 110.0], 1.0) is None


def test_cagr_zero_initial_equity():
    assert cagr([0.0, 110.0], 365.0) is None


def test_cagr_one_year_doubling():
    result = cagr([100.0, 200.0], 365.0)
    assert result is not None
    assert abs(result - 1.0) < 0.01


def test_calmar_zero_drawdown_returns_none():
    assert calmar_ratio([100.0, 110.0, 120.0], 400.0) is None


def test_profit_factor_no_losses_returns_none():
    assert profit_factor([10.0, 20.0, 5.0]) is None


def test_profit_factor_known_values():
    result = profit_factor([10.0, 20.0, -10.0])
    assert result is not None
    assert abs(result - 3.0) < 0.01


def test_expectancy_empty_returns_none():
    assert expectancy([]) is None


def test_expectancy_known():
    result = expectancy([10.0, 10.0, -10.0])
    assert result is not None
    assert abs(result - 3.333) < 0.01


def test_recovery_factor_zero_drawdown_returns_none():
    assert recovery_factor([10.0, 20.0], [100.0, 110.0, 120.0]) is None


def test_recovery_factor_known():
    result = recovery_factor([10.0], [100.0, 120.0, 90.0])
    assert result is not None
    assert abs(result - (10.0 / 30.0)) < 0.01
