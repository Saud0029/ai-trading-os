# Phase 12 — Agent Events Deadlock Fix + System Hardening

**Date:** 2026-05-19
**Status:** Approved
**Scope:** Backend only. No frontend changes. No modifications to completed systems.

---

## Problem Statement

Phase 11 validation revealed a recurring deadlock on the `agent_events` table. Root cause: `_ensure_partition()` runs `CREATE TABLE` and `CREATE INDEX` DDL inside the same transaction as the INSERT. Five agents hit this concurrently on startup, producing RowExclusiveLock deadlocks on the partition metadata. The existing retry-with-backoff in `event_store.py` retries the DDL on each attempt, making the problem worse under load.

Secondary goals: initialize Alembic as the single source of truth for schema evolution, harden the database connection pool, and clean up event logging.

---

## Goals

1. Eliminate agent_events deadlocks permanently
2. Serialize event writes via asyncio.Queue single-writer
3. Establish Alembic as sole schema owner (full baseline)
4. Improve DB pool config (recycle, timeout, statement limit)
5. Improve event logging recovery behavior
6. Keep all completed systems untouched

---

## Constraints

- Do not modify: strategies, trading loop, risk engine, broker, integrations, portfolio, backtest, all API routers, all frontend code, decision_store, learning_store
- No circuit breaker
- No additional persistence redesign
- No speculative abstractions
- Changes isolated to the minimum necessary files

---

## Architecture

### Files Modified

| File | Change |
|---|---|
| `app/core/database.py` | Pool config improvements; remove `create_all` and `init_ai_tables()` ownership; add startup validation via `to_regclass` |
| `app/ai/persistence/event_store.py` | `save_event()` delegates to `event_writer.enqueue()`; returns `bool`; all retry/backoff logic removed |
| `app/main.py` | Start/stop event writer task; updated startup sequence |

### Files Added

| File | Purpose |
|---|---|
| `app/ai/persistence/event_writer.py` | asyncio.Queue single-writer task (~70 lines) |
| `backend/alembic.ini` | Alembic configuration |
| `backend/alembic/env.py` | Async SQLAlchemy env for autogenerate |
| `backend/alembic/versions/0001_baseline.py` | Full schema baseline — all current ORM tables |
| `backend/alembic/versions/0002_agent_events_plain_table.py` | Drops partitioned table; creates plain indexed table |
| `tests/test_event_writer.py` | 9 writer tests (see Testing section) |

### Startup Sequence

```
Postgres health check
→ Redis health check
→ [deployment step: alembic upgrade head]   ← not in app code
→ init_db()                                  ← validates tables exist
→ event_writer.start()
→ agent_manager.start_all()   (paper/live only)
→ integration_manager.start_all()   (paper/live only)
→ trading_loop.start()   (paper/live only)
```

`alembic upgrade head` runs as a deployment step, not inside the application. On existing databases, operators run `alembic stamp 0001` once manually to mark the baseline as already applied, then run `alembic upgrade head` to apply migration 0002. On a fresh database, `alembic upgrade head` applies both migrations in sequence.

---

## Section 1: agent_events Table Redesign

### Current (removed)

Partitioned table (`PARTITION BY RANGE (created_at)`) with monthly child partitions. `_ensure_partition()` runs DDL inside each INSERT transaction. Causes RowExclusiveLock deadlocks when multiple agents write concurrently.

### New (plain indexed table)

```sql
CREATE TABLE agent_events (
    event_id       TEXT        NOT NULL PRIMARY KEY,
    agent_name     TEXT        NOT NULL,
    event_type     TEXT        NOT NULL,
    payload        JSONB       NOT NULL,
    correlation_id TEXT        NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_agent_events_created_at  ON agent_events (created_at DESC);
CREATE INDEX idx_agent_events_agent_name  ON agent_events (agent_name, created_at DESC);
CREATE INDEX idx_agent_events_correlation ON agent_events (correlation_id);
CREATE INDEX idx_agent_events_type        ON agent_events (event_type, created_at DESC);
```

### Migration 0002 Steps

1. `DROP TABLE IF EXISTS agent_events CASCADE` — removes partitioned table and all child partitions (`agent_events_YYYY_MM`)
2. `CREATE TABLE agent_events (...)` with 4 indexes above
3. No data migration — event log is audit-only; existing data is disposable

### init_db() Revised Responsibilities

- Confirm Postgres is reachable
- `SELECT to_regclass('agent_events')` — if result is `None`, raise `RuntimeError` with message: `"agent_events table not found. Run: alembic upgrade head"`
- Remove `Base.metadata.create_all` call
- Remove `init_ai_tables()` call entirely

---

## Section 2: asyncio.Queue Single-Writer

### Module: `app/ai/persistence/event_writer.py`

**Queue:** `asyncio.Queue(maxsize=1000)` — bounded.

**Enqueue behavior (`event_store.save_event()` calls this internally):**
- `await asyncio.wait_for(queue.put(event), timeout=0.1)` — 100ms grace period before dropping
- On `asyncio.TimeoutError`:
  - First overflow in this process lifetime → log `WARNING`
  - Subsequent overflows → log `DEBUG`
  - Increment `dropped_events` counter

**Writer loop:**
```
while running:
    event = await queue.get()
    try:
        INSERT INTO agent_events (plain INSERT, no DDL)
        retry up to 3× on transient errors (OperationalError, InterfaceError)
        backoff: 50ms → 100ms → 200ms
    except non-retryable:
        log WARNING; drop event
    finally:
        queue.task_done()
```

**Graceful shutdown:**
- `stop()` sets stop flag
- Drains remaining queue items with 5-second timeout
- Cancels writer task after drain or timeout
- Agents are never blocked during shutdown

**Metrics (in-process only, no external system):**
- `queue_size` — `queue.qsize()` at any moment
- `dropped_events` — integer counter, incremented on timeout drop

**Interface contract toward agents:**
- `event_store.save_event(event) -> bool` — `True` if enqueued, `False` if dropped
- Agents call `event_store.save_event()` exactly as today
- Agents have no knowledge of queue, writer, or overflow behavior

---

## Section 3: Alembic Setup

### Configuration

`alembic.ini` in `backend/` root. Database URL read from environment variable — no credentials in the file.

`alembic/env.py` configured for async SQLAlchemy (asyncpg). Imports `Base` from `app.core.database` so autogenerate can introspect all ORM models.

### Migrations

**`0001_baseline.py`** — full schema baseline:
- All ORM tables from all prior phases: `trades`, `positions`, `ohlcv_bars`, `backtest_runs`, `ai_decisions`, `ai_lessons`, `strategy_instances`, and any supporting tables
- All indexes and constraints
- `agent_events` is NOT included here (it is the subject of 0002)
- Existing databases: operator runs `alembic stamp 0001` once to mark baseline as applied without re-running DDL

**`0002_agent_events_plain_table.py`** — the fix:
- `down_revision = '0001'`
- Upgrade: drop partitioned table + child partitions, create plain table with 4 indexes
- Downgrade: drop plain table, recreate partitioned table structure (without partition children — reversibility is confirmed, not full data recovery)

### Deployment Flow

```
# First deploy on existing database:
alembic stamp 0001    # mark baseline as already applied
alembic upgrade head  # apply 0002

# Fresh database:
alembic upgrade head  # applies 0001 then 0002
```

---

## Section 4: DB Pool Config Improvements

Changes to `app/core/database.py` engine creation only:

```python
engine = create_async_engine(
    _async_url,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=1800,          # recycle connections after 30 min
    pool_timeout=30,            # fail fast if no connection available in pool
    connect_args={
        "statement_timeout": "10000",   # 10s max per statement (real-time system)
        "command_timeout": 60,          # 60s asyncpg socket-level timeout
    },
)
```

`pool_recycle=1800` prevents silent failures after Postgres restarts or network interruptions. `statement_timeout=10000` ensures runaway queries fail fast — 10s is abnormal for any query in this system.

---

## Section 5: Logging Improvements

**Two targeted changes only:**

1. `event_store.py` — `save_event()` no longer logs anything. Writer owns all logging. `event_store.py` returns `bool` from `enqueue()` result only.

2. `base_agent._emit_event()` — the `except Exception` around `event_store.save_event()` is replaced with a check on the returned `bool`. If `False` (dropped), log at `DEBUG`. No `WARNING` from agents — the writer already logged it. Non-expected exceptions remain at `WARNING`.

No other logging changes anywhere in the system.

---

## Section 6: Testing

**New file: `tests/test_event_writer.py`**

Nine tests, all using mocked DB sessions — no live Postgres required:

| Test | Validates |
|---|---|
| `test_enqueue_and_drain` | One event in, one INSERT out |
| `test_overflow_drops_after_timeout` | `wait_for` times out, `dropped_events` increments, WARNING logged once |
| `test_subsequent_overflows_log_debug` | Second overflow logs at DEBUG not WARNING |
| `test_graceful_shutdown_drains_queue` | 10 events enqueued, stop() called, all 10 written before task ends |
| `test_retry_on_transient_error` | OperationalError on first attempt, success on second |
| `test_metrics_queue_size_and_dropped` | Counters accurate throughout lifecycle |
| `test_writer_recovers_after_db_disconnect` | DB unavailable → events queue → DB restored → queue drains correctly |
| `test_migration_upgrade_downgrade_upgrade` | `alembic upgrade head` → `downgrade -1` → `upgrade head` against real Postgres in Docker |
| `test_burst_2000_events` | 2000 events enqueued rapidly; verify `queue_size`, `dropped_events`, writer alive, no deadlocks |

**Existing tests:** All 279 pass unchanged. No existing test touches `event_store.py` or `event_writer.py`.

---

## Definition of Done

- [ ] `alembic upgrade head` runs cleanly on fresh database
- [ ] `alembic upgrade head` runs cleanly on existing database (after `stamp 0001`)
- [ ] Upgrade → downgrade → upgrade cycle completes without error
- [ ] Backend starts in paper mode with no `event_store_save_failed` warnings in logs
- [ ] All 9 new writer tests pass
- [ ] All 279 existing tests continue to pass
- [ ] `docker-compose up` brings up full stack cleanly
- [ ] `/api/health` returns `ok` with `mode: backtest`
