from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.engine.trading_loop import TradingLoop
from app.strategies.base import Candle, Signal, StrategyConfig, StrategyState


def _candle(price: float) -> Candle:
    ts = datetime.now(timezone.utc)
    p = Decimal(str(price))
    return Candle(timestamp=ts, open=p, high=p, low=p, close=p, volume=Decimal("1"))


def _config(symbol: str = "BTC/USDT") -> StrategyConfig:
    return StrategyConfig(
        strategy_id="test_strat", impl="rsi", symbol=symbol, max_open_trades=1
    )


def _make_db_execute_result(rows: list, scalar_one: object = None) -> MagicMock:
    """Build a synchronous MagicMock that satisfies result.scalars().all() and
    result.scalar_one_or_none() — needed because Python 3.14 makes AsyncMock.return_value
    an AsyncMock (not MagicMock), so attribute calls on it return coroutines."""
    result = MagicMock()
    result.scalars.return_value.all.return_value = rows
    result.scalar_one_or_none.return_value = scalar_one
    return result


@pytest.mark.asyncio
async def test_hold_signal_skipped() -> None:
    loop = TradingLoop()
    mock_strategy = MagicMock()
    mock_strategy.config = _config()
    mock_strategy.state = StrategyState.RUNNING
    mock_strategy.analyze.return_value = Signal(action="hold", symbol="BTC/USDT")

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([])

    broker_mock = AsyncMock()
    loop._broker = broker_mock

    with patch("app.engine.trading_loop.strategy_manager") as mock_sm:
        mock_sm._instances = {"test_strat": mock_strategy}
        with patch("app.engine.trading_loop.get_balance", return_value=Decimal("10000")):
            with patch("app.engine.trading_loop.get_daily_pnl", return_value=Decimal("0")):
                await loop._run_strategies("BTC/USDT", [_candle(50000)] * 25, Decimal("50000"), mock_db)

    broker_mock.submit_order.assert_not_called()


@pytest.mark.asyncio
async def test_buy_signal_rejected_by_daily_loss_limit() -> None:
    loop = TradingLoop()
    mock_strategy = MagicMock()
    mock_strategy.config = _config()
    mock_strategy.state = StrategyState.RUNNING
    mock_strategy.analyze.return_value = Signal(action="buy", symbol="BTC/USDT")

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([])

    broker_mock = AsyncMock()
    loop._broker = broker_mock

    with patch("app.engine.trading_loop.strategy_manager") as mock_sm:
        mock_sm._instances = {"test_strat": mock_strategy}
        with patch("app.engine.trading_loop.get_balance", return_value=Decimal("10000")):
            with patch("app.engine.trading_loop.get_daily_pnl", return_value=Decimal("-500")):
                with patch("app.engine.trading_loop.event_bus") as mock_bus:
                    mock_bus.publish = AsyncMock()
                    await loop._run_strategies("BTC/USDT", [_candle(50000)] * 25, Decimal("50000"), mock_db)

    broker_mock.submit_order.assert_not_called()


@pytest.mark.asyncio
async def test_buy_signal_executes_and_persists_trade() -> None:
    loop = TradingLoop()
    mock_strategy = MagicMock()
    mock_strategy.config = _config()
    mock_strategy.state = StrategyState.RUNNING
    mock_strategy.analyze.return_value = Signal(
        action="buy",
        symbol="BTC/USDT",
        entry_price=Decimal("50000"),
        stop_loss=Decimal("49000"),
        take_profit=Decimal("52000"),
    )

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([], scalar_one=None)

    from app.engine.broker.base import FillResult
    broker_mock = AsyncMock()
    broker_mock.submit_order.return_value = FillResult(
        order_id="test-order",
        symbol="BTC/USDT",
        side="long",
        filled_quantity=Decimal("0.002"),
        fill_price=Decimal("50000"),
        commission=Decimal("0.1"),
        success=True,
    )
    loop._broker = broker_mock

    with patch("app.engine.trading_loop.strategy_manager") as mock_sm:
        mock_sm._instances = {"test_strat": mock_strategy}
        with patch("app.engine.trading_loop.get_balance", return_value=Decimal("10000")):
            with patch("app.engine.trading_loop.get_daily_pnl", return_value=Decimal("0")):
                with patch("app.engine.trading_loop.set_balance", new_callable=AsyncMock):
                    with patch("app.engine.trading_loop.event_bus") as mock_bus:
                        mock_bus.publish = AsyncMock()
                        await loop._run_strategies(
                            "BTC/USDT", [_candle(50000)] * 25, Decimal("50000"), mock_db
                        )

    broker_mock.submit_order.assert_called_once()
    mock_db.add.assert_called()
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_max_open_trades_blocks_second_trade() -> None:
    loop = TradingLoop()
    mock_strategy = MagicMock()
    mock_strategy.config = _config()
    mock_strategy.config.max_open_trades = 1
    mock_strategy.state = StrategyState.RUNNING
    mock_strategy.analyze.return_value = Signal(action="buy", symbol="BTC/USDT")

    from app.models.trade import Trade as TradeModel
    existing_trade = MagicMock(spec=TradeModel)
    existing_trade.strategy_id = "test_strat"
    existing_trade.status = "open"

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([existing_trade])

    broker_mock = AsyncMock()
    loop._broker = broker_mock

    with patch("app.engine.trading_loop.strategy_manager") as mock_sm:
        mock_sm._instances = {"test_strat": mock_strategy}
        with patch("app.engine.trading_loop.get_balance", return_value=Decimal("10000")):
            with patch("app.engine.trading_loop.get_daily_pnl", return_value=Decimal("0")):
                await loop._run_strategies("BTC/USDT", [_candle(50000)] * 25, Decimal("50000"), mock_db)

    broker_mock.submit_order.assert_not_called()


@pytest.mark.asyncio
async def test_check_exits_long_hits_stop_loss() -> None:
    loop = TradingLoop()
    from app.models.trade import Trade as TradeModel
    mock_trade = MagicMock(spec=TradeModel)
    mock_trade.id = "test-trade-id"
    mock_trade.symbol = "BTC/USDT"
    mock_trade.side = "long"
    mock_trade.stop_loss = Decimal("49000")
    mock_trade.take_profit = Decimal("52000")
    mock_trade.quantity = Decimal("0.001")
    mock_trade.entry_price = Decimal("50000")
    mock_trade.commission = Decimal("0.05")
    mock_trade.strategy_id = "test_strat"

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([mock_trade], scalar_one=None)

    from app.engine.broker.base import FillResult
    broker_mock = AsyncMock()
    broker_mock.close_position.return_value = FillResult(
        order_id="close-order",
        symbol="BTC/USDT",
        side="close",
        filled_quantity=Decimal("0.001"),
        fill_price=Decimal("48500"),
        commission=Decimal("0.05"),
        success=True,
    )
    loop._broker = broker_mock

    with patch("app.engine.trading_loop.get_balance", return_value=Decimal("10000")):
        with patch("app.engine.trading_loop.set_balance", new_callable=AsyncMock):
            with patch("app.engine.trading_loop.update_daily_pnl", new_callable=AsyncMock, return_value=Decimal("-1.5")):
                with patch("app.engine.trading_loop.strategy_manager") as mock_sm:
                    mock_sm.get.side_effect = KeyError
                    with patch("app.engine.trading_loop.event_bus") as mock_bus:
                        mock_bus.publish = AsyncMock()
                        # Price at 48500 — below stop_loss of 49000
                        await loop._check_exits("BTCUSDT", Decimal("48500"), mock_db)

    broker_mock.close_position.assert_called_once()
    mock_db.commit.assert_called_once()


@pytest.mark.asyncio
async def test_check_exits_long_above_stop_no_close() -> None:
    loop = TradingLoop()
    from app.models.trade import Trade as TradeModel
    mock_trade = MagicMock(spec=TradeModel)
    mock_trade.id = "test-trade-id"
    mock_trade.symbol = "BTC/USDT"
    mock_trade.side = "long"
    mock_trade.stop_loss = Decimal("49000")
    mock_trade.take_profit = Decimal("52000")

    mock_db = AsyncMock()
    mock_db.execute.return_value = _make_db_execute_result([mock_trade])

    broker_mock = AsyncMock()
    loop._broker = broker_mock

    # Price is 50500 — between SL and TP, no exit
    await loop._check_exits("BTCUSDT", Decimal("50500"), mock_db)

    broker_mock.close_position.assert_not_called()
