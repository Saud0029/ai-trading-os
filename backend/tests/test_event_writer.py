"""Unit tests for EventWriter — asyncio.Queue single-writer.

All DB calls are mocked. No live Postgres required.
"""
from __future__ import annotations

import asyncio
import logging
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.exc import InterfaceError, OperationalError

from app.ai.schemas.events import AgentEvent


def make_event(agent_name: str = "test_agent", event_type: str = "test_event") -> AgentEvent:
    return AgentEvent(
        event_id=str(uuid.uuid4()),
        agent_name=agent_name,
        event_type=event_type,
        payload={"test": True},
        correlation_id=str(uuid.uuid4()),
        timestamp=datetime.now(timezone.utc),
    )


def make_mock_engine(side_effect: Any = None) -> tuple[MagicMock, AsyncMock]:
    """Return (mock_engine, mock_conn) where engine.begin() is an async ctx manager."""
    mock_conn = AsyncMock()
    if side_effect is not None:
        mock_conn.execute.side_effect = side_effect

    @asynccontextmanager
    async def mock_begin():
        yield mock_conn

    mock_engine = MagicMock()
    mock_engine.begin = mock_begin
    return mock_engine, mock_conn


# ── Test 1: basic enqueue and drain ──────────────────────────────────────────

async def test_enqueue_and_drain():
    """One event enqueued → writer inserts it exactly once."""
    from app.ai.persistence.event_writer import EventWriter

    mock_engine, mock_conn = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        writer_task = asyncio.create_task(writer.run())

        event = make_event()
        result = await writer.enqueue(event)
        assert result is True

        await asyncio.sleep(0.2)  # let writer drain

        assert mock_conn.execute.call_count == 1
        assert writer.queue_size == 0

        await writer.stop()
        writer_task.cancel()
        try:
            await writer_task
        except asyncio.CancelledError:
            pass


# ── Test 2: overflow drops after timeout + WARNING logged once ───────────────

async def test_overflow_drops_after_timeout(caplog: pytest.LogCaptureFixture):
    """Queue full → wait_for times out → dropped_events increments → WARNING logged."""
    from app.ai.persistence.event_writer import EventWriter, _QUEUE_MAXSIZE

    mock_engine, _ = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        # Do NOT start writer.run() — queue will not drain

        # Fill the queue to capacity directly
        for _ in range(_QUEUE_MAXSIZE):
            writer._queue.put_nowait(make_event())

        with caplog.at_level(logging.WARNING, logger="app.ai.persistence.event_writer"):
            dropped = await writer.enqueue(make_event())

        assert dropped is False
        assert writer.dropped_events == 1
        assert any("event_writer_overflow" in r.message for r in caplog.records)
        warning_records = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warning_records) >= 1


# ── Test 3: subsequent overflows log at DEBUG ─────────────────────────────────

async def test_subsequent_overflows_log_debug(caplog: pytest.LogCaptureFixture):
    """Second and later overflows log at DEBUG, not WARNING."""
    from app.ai.persistence.event_writer import EventWriter, _QUEUE_MAXSIZE

    mock_engine, _ = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        # Fill queue
        for _ in range(_QUEUE_MAXSIZE):
            writer._queue.put_nowait(make_event())

        # First overflow → WARNING
        await writer.enqueue(make_event())
        assert writer._overflow_warned is True

        # Second overflow → must be DEBUG
        with caplog.at_level(logging.DEBUG, logger="app.ai.persistence.event_writer"):
            caplog.clear()
            await writer.enqueue(make_event())

        assert writer.dropped_events == 2
        debug_records = [r for r in caplog.records if r.levelno == logging.DEBUG]
        warning_records = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(debug_records) >= 1
        assert len(warning_records) == 0


# ── Test 4: graceful shutdown drains queue ────────────────────────────────────

async def test_graceful_shutdown_drains_queue():
    """10 events enqueued → stop() called → all 10 written before task ends."""
    from app.ai.persistence.event_writer import EventWriter

    mock_engine, mock_conn = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        writer_task = asyncio.create_task(writer.run())

        for _ in range(10):
            await writer.enqueue(make_event())

        await writer.stop()
        writer_task.cancel()
        try:
            await writer_task
        except asyncio.CancelledError:
            pass

        assert mock_conn.execute.call_count == 10
        assert writer.queue_size == 0


# ── Test 5: retry on transient OperationalError ───────────────────────────────

async def test_retry_on_transient_error():
    """OperationalError on first attempt → retry → succeeds on second."""
    from app.ai.persistence.event_writer import EventWriter

    call_count = 0

    async def flaky_execute(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise OperationalError("connection refused", None, None)

    mock_engine, mock_conn = make_mock_engine(side_effect=flaky_execute)

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        writer_task = asyncio.create_task(writer.run())

        await writer.enqueue(make_event())
        await asyncio.sleep(0.5)  # allow for retry backoff (50ms)

        assert call_count == 2  # failed once, succeeded on retry
        assert writer.queue_size == 0

        await writer.stop()
        writer_task.cancel()
        try:
            await writer_task
        except asyncio.CancelledError:
            pass


# ── Test 6: queue_size and dropped_events metrics ─────────────────────────────

async def test_metrics_queue_size_and_dropped():
    """queue_size and dropped_events counters are accurate throughout lifecycle."""
    from app.ai.persistence.event_writer import EventWriter, _QUEUE_MAXSIZE

    mock_engine, _ = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        # Do not start writer.run() — queue does not drain

        assert writer.queue_size == 0
        assert writer.dropped_events == 0

        # Enqueue 5 events directly (bypassing wait_for)
        for _ in range(5):
            writer._queue.put_nowait(make_event())

        assert writer.queue_size == 5
        assert writer.dropped_events == 0

        # Fill remaining capacity
        for _ in range(_QUEUE_MAXSIZE - 5):
            writer._queue.put_nowait(make_event())

        assert writer.queue_size == _QUEUE_MAXSIZE

        # One more should drop
        result = await writer.enqueue(make_event())
        assert result is False
        assert writer.dropped_events == 1
        assert writer.queue_size == _QUEUE_MAXSIZE  # still full


# ── Test 7: writer recovers after DB disconnect ───────────────────────────────

async def test_writer_recovers_after_db_disconnect():
    """DB fails for first event (all 3 retries), recovers for second event."""
    from app.ai.persistence.event_writer import EventWriter

    call_count = 0

    async def failing_then_recovering(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        # First 3 calls (event 1, all retries) → fail
        if call_count <= 3:
            raise OperationalError("connection refused", None, None)
        # Calls 4+ (event 2) → succeed

    mock_engine, mock_conn = make_mock_engine(side_effect=failing_then_recovering)

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        writer_task = asyncio.create_task(writer.run())

        # Event 1: DB down — will fail all 3 retries (50ms + 100ms + 200ms = ~350ms)
        await writer.enqueue(make_event())
        # Event 2: DB up — will succeed on first attempt
        await writer.enqueue(make_event())

        # Wait for both events to be processed (including all retries)
        await asyncio.sleep(2.0)

        # 3 failed attempts for event 1 + 1 success for event 2
        assert call_count == 4
        assert writer.queue_size == 0

        # Writer is still alive
        assert not writer_task.done()

        await writer.stop()
        writer_task.cancel()
        try:
            await writer_task
        except asyncio.CancelledError:
            pass


# ── Test 8: burst 2000 events ─────────────────────────────────────────────────

async def test_burst_2000_events():
    """2000 events enqueued rapidly: queue drains to 0, writer alive, accounted for."""
    from app.ai.persistence.event_writer import EventWriter

    mock_engine, mock_conn = make_mock_engine()

    with patch("app.ai.persistence.event_writer.engine", mock_engine):
        writer = EventWriter()
        writer_task = asyncio.create_task(writer.run())

        # Enqueue 2000 events as fast as possible
        for _ in range(2000):
            await writer.enqueue(make_event())

        # Allow writer to drain everything
        await asyncio.sleep(2.0)

        assert writer.queue_size == 0
        assert not writer_task.done(), "Writer task must still be alive"

        written = mock_conn.execute.call_count
        total_accounted = written + writer.dropped_events
        assert total_accounted == 2000, (
            f"written={written} + dropped={writer.dropped_events} should equal 2000"
        )

        await writer.stop()
        writer_task.cancel()
        try:
            await writer_task
        except asyncio.CancelledError:
            pass


# ── Test 9: event_store.save_event delegates to event_writer ─────────────────

async def test_event_store_delegates_to_event_writer():
    """event_store.save_event() calls event_writer.enqueue() and returns its bool result."""
    from app.ai.persistence.event_store import EventStore
    from app.ai.persistence.event_writer import EventWriter

    writer = EventWriter()
    enqueue_calls = []

    async def mock_enqueue(event: AgentEvent) -> bool:
        enqueue_calls.append(event)
        return True

    writer.enqueue = mock_enqueue  # type: ignore[method-assign]

    store = EventStore()
    event = make_event()

    with patch("app.ai.persistence.event_store.event_writer", writer):
        result = await store.save_event(event)

    assert result is True
    assert len(enqueue_calls) == 1
    assert enqueue_calls[0].event_id == event.event_id
