from decimal import Decimal

from app.portfolio.drawdown import compute_drawdown, summary_from_result, to_drawdown_report


def test_empty_input():
    result = compute_drawdown([])
    assert result.max_drawdown_pct == 0.0
    assert result.max_drawdown_usd == 0.0
    assert result.current_drawdown_pct == 0.0
    assert result.drawdown_duration_bars == 0


def test_monotone_increasing_no_drawdown():
    pairs = [("t1", 100.0), ("t2", 110.0), ("t3", 120.0)]
    result = compute_drawdown(pairs)
    assert result.max_drawdown_pct == 0.0
    assert result.max_drawdown_usd == 0.0


def test_known_peak_trough():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    assert abs(result.max_drawdown_pct - 0.25) < 0.001
    assert abs(result.max_drawdown_usd - 30.0) < 0.01


def test_current_drawdown_when_at_trough():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    assert abs(result.current_drawdown_pct - 0.25) < 0.001


def test_no_current_drawdown_at_peak():
    pairs = [("t1", 100.0), ("t2", 90.0), ("t3", 110.0)]
    result = compute_drawdown(pairs)
    assert result.current_drawdown_pct == 0.0


def test_drawdown_duration_tracked():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 110.0), ("t4", 115.0), ("t5", 125.0)]
    result = compute_drawdown(pairs)
    assert result.drawdown_duration_bars >= 2


def test_summary_from_result():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    summary = summary_from_result(result)
    assert summary.max_drawdown_pct == result.max_drawdown_pct
    assert summary.max_drawdown_usd == Decimal(str(result.max_drawdown_usd))


def test_to_drawdown_report_curve_length():
    pairs = [("t1", 100.0), ("t2", 120.0), ("t3", 90.0)]
    result = compute_drawdown(pairs)
    report = to_drawdown_report(result, "all")
    assert len(report.curve) == 3
    assert report.window == "all"
