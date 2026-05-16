# Phase 6 — AI Multi-Agent System Design

**Date:** 2026-05-16  
**Status:** Approved  
**Project:** AI Trading OS

---

## Overview

Phase 6 adds an AI-assisted multi-agent analysis layer to the trading platform. Five independent agents coordinate via Redis pub/sub. A deterministic `StubProvider` powers all AI analysis at zero cost. A provider adapter pattern allows future Claude or OpenAI integration without rebuilding.

**Hard constraint:** AI analyzes only. AI cannot execute trades. The pipeline `Strategy Signal → AI Analysis → Rule Gate → Risk Engine → Execution` is mandatory and enforced in code.

---

## Module Structure

```
backend/app/ai/
├── __init__.py
├── providers/
│   ├── __init__.py
│   ├── base.py          # AIProvider ABC, AnalysisContext, AIAnalysis types
│   └── stub.py          # StubProvider — deterministic, zero API cost
├── agents/
│   ├── __init__.py
│   ├── base.py          # BaseAgent — lifespan loop, heartbeat, restart protection
│   ├── market_scanner.py
│   ├── strategy.py
│   ├── risk.py
│   ├── execution.py
│   └── learning.py
├── schemas/
│   ├── __init__.py
│   ├── analysis.py      # MarketCondition, AnalysisContext, AIAnalysis
│   ├── events.py        # AgentEvent
│   ├── learning.py      # TradeOutcome, Lesson
│   └── agent.py         # AgentStatus
├── persistence/
│   ├── __init__.py
│   ├── decision_store.py
│   ├── learning_store.py
│   └── event_store.py
├── rule_gate.py         # Validates AI output before risk engine
├── manager.py           # AgentManager — lifespan, watchdog, restart protection
└── events.py            # Redis channel constants
```

---

## Schemas

### `schemas/analysis.py`

```python
class MarketCondition(BaseModel):
    symbol: str
    trend: Literal["bullish", "bearish", "sideways"]
    volatility: Literal["low", "medium", "high"]
    momentum: float                    # -1.0 to 1.0
    volume_profile: Literal["above_avg", "average", "below_avg"]
    timestamp: datetime

class AnalysisContext(BaseModel):
    symbol: str
    timeframe: str
    market_condition: MarketCondition
    strategy_name: str
    signal_direction: Literal["buy", "sell"]
    indicator_snapshot: dict[str, float]

class AIAnalysis(BaseModel):
    decision_id: str                   # UUID — audit trail, learning linkage, replay
    recommendation: Literal["proceed", "hold", "reject"]
    confidence_score: float            # 0.0–1.0
    reasoning: str
    risk_flags: list[str]
    provider: str                      # "stub" | "claude" | "openai"
    latency_ms: float
    timestamp: datetime
    metadata: dict[str, Any] = {}     # token usage, model name, prompt version, diagnostics
```

### `schemas/events.py`

```python
class AgentEvent(BaseModel):
    event_id: str
    agent_name: str
    event_type: str
    payload: dict[str, Any]           # typed flexibility
    correlation_id: str               # tracks full lifecycle
    timestamp: datetime
```

### `schemas/learning.py`

```python
class TradeOutcome(BaseModel):
    decision_id: str
    correlation_id: str
    symbol: str
    strategy_name: str
    direction: str
    confidence_score: float
    pnl_realized: float
    outcome: Literal["win", "loss", "breakeven"]
    market_condition_at_entry: MarketCondition
    timestamp: datetime

class Lesson(BaseModel):
    lesson_id: str
    correlation_id: str
    pattern: str
    occurrences: int
    avg_pnl_impact: float
    created_at: datetime
    updated_at: datetime
```

### `schemas/agent.py`

```python
class AgentStatus(BaseModel):
    agent_name: str
    state: Literal["starting", "running", "degraded", "stopped"]
    last_heartbeat: datetime
    last_event_type: str | None
    events_processed: int
    errors: int
    restart_count: int
    heartbeat_age_seconds: float      # computed at call time
```

---

## Provider Adapter Pattern

```python
# providers/base.py
class AIProvider(ABC):
    @abstractmethod
    async def analyze(self, context: AnalysisContext) -> AIAnalysis: ...

    @property
    @abstractmethod
    def provider_name(self) -> str: ...
```

`StubProvider` logic (deterministic, no network):
- RSI > 70 + bearish → `reject`, confidence 0.85, flag `"overbought"`
- Momentum > 0.5 + bullish + above_avg volume → `proceed`, confidence 0.78
- Sideways → `hold`, confidence 0.60
- Default → `hold`, confidence 0.55

Swapping to Claude: implement `ClaudeProvider(AIProvider)`, set provider in config. No other changes.

---

## Agent Architecture

### BaseAgent

```python
class BaseAgent(ABC):
    name: str
    subscribe_channels: list[str]
    restart_count: int = 0
    max_restarts: int = 5
    last_heartbeat: datetime

    async def start(self) -> None
    async def stop(self) -> None
    async def _run_with_restart(self) -> None   # exponential backoff, 2^n seconds capped at 60s
    async def _run_loop(self) -> None
    async def handle_message(self, channel: str, data: dict[str, Any]) -> None  # abstract
    async def publish(self, channel: str, payload: dict[str, Any]) -> None
    async def _heartbeat(self) -> None           # every 15s → ai:agent_status
```

State transitions: `starting → running → degraded` (after max_restarts) or `stopped`.  
Each restart emits `agent_failure` event to `ai:agent_events`.

### Redis Channel Map

| Agent | Subscribes | Publishes |
|---|---|---|
| MarketScannerAgent | internal timer | `ai:market_conditions` |
| StrategyAgent | `ai:market_conditions` | `ai:signals` |
| RiskAgent | `ai:signals` | `ai:risk_approved`, `ai:risk_rejected` |
| ExecutionAgent | `ai:risk_approved` | `ai:trade_outcomes` |
| LearningAgent | `ai:trade_outcomes`, `ai:risk_rejected` | DB only |

Cross-cutting (all agents): `ai:agent_events`, `ai:agent_status`

### AgentManager

- Starts 5 agents + 1 watchdog with `asyncio.gather` in FastAPI lifespan
- Watchdog runs every 20s; stale heartbeat threshold = 45s
- Stale agent → state = `"degraded"`, emits `agent_health_warning`
- `get_all_statuses()` → feeds `/api/ai/agents/status`

---

## Rule Gate

`rule_gate.py` sits between AI analysis and the risk engine:

```python
async def validate(analysis: AIAnalysis, context: AnalysisContext) -> RuleGateResult:
    # Checks: confidence threshold, symbol whitelist, direction sanity, flag severity
    # Returns: passed=True/False, reason, gate_version
```

Only `RuleGateResult(passed=True)` signals proceed to `engine/risk.py`. The existing risk engine is called unchanged.

---

## Persistence Layer

### Tables

**`ai_decisions`**
```sql
decision_id, correlation_id, symbol, strategy_name, signal_direction,
recommendation, confidence_score, reasoning, risk_flags (JSONB),
provider, latency_ms, metadata (JSONB), market_condition (JSONB),
indicator_snapshot (JSONB), rule_gate_passed, risk_engine_passed,
executed, created_at
```

**`agent_events`** (partitioned by month on `created_at`)
```sql
event_id, agent_name, event_type, payload (JSONB), correlation_id, created_at
```
Index: `(created_at, agent_name)` per partition.

**`ai_lessons`**
```sql
lesson_id, correlation_id, pattern, occurrences, avg_pnl_impact,
last_seen_at, created_at
```

`correlation_id` present in all three tables — single query reconstructs full lifecycle.  
`ai_decisions` and `ai_lessons` are retention-exempt.

### Store Interfaces

```python
# DecisionStore
async def save(analysis, context, rule_gate_passed, risk_engine_passed, executed) -> None
async def get_recent(filters: DecisionFilter, page, page_size) -> tuple[list[dict], int]
async def get_by_id(decision_id: str) -> dict | None

# LearningStore
async def record_outcome(outcome: TradeOutcome) -> None
async def upsert_lesson(pattern: str, pnl_impact: float, correlation_id: str) -> None
async def get_lessons(limit: int) -> list[Lesson]
async def get_market_conditions(symbol: str, limit: int) -> list[MarketCondition]

# EventStore
async def save_event(event: AgentEvent) -> None
async def replay(from_ts, to_ts, agent_name=None) -> list[AgentEvent]   # max 1000
async def cleanup(retention_days: int) -> int   # returns deleted count; never touches decisions/lessons
```

---

## API Endpoints

All endpoints are read-only except cleanup. No AI endpoint triggers execution.

```
GET  /api/ai/decisions                     # paginated, filterable
GET  /api/ai/decisions/{decision_id}       # single decision
GET  /api/ai/agents/status                 # all agents + watchdog health
GET  /api/ai/market-conditions             # recent per symbol
GET  /api/ai/lessons                       # paginated lessons
GET  /api/ai/events/replay                 # ?from=&to=&agent= (max 1000)
POST /api/ai/events/cleanup                # requires confirm=true + retention_days
```

### Cleanup request body:
```json
{ "retention_days": 30, "confirm": true }
```
`confirm: false` or absent → 422 before any DB call.

### Decision filters (`GET /api/ai/decisions`):
`?symbol=&strategy=&provider=&recommendation=&from=&to=&page=&page_size=`

---

## Frontend Additions

### New components

| Component | Purpose |
|---|---|
| `AIDecisionPanel.tsx` | Table of recent decisions; expandable rows; filter bar |
| `AgentActivityPanel.tsx` | 5-card grid; live state via WebSocket |
| `AIConfidenceDisplay.tsx` | Gauge 0–1; color-coded; last reasoning snippet |
| `LearningHistorySection.tsx` | Lessons table; paginated; read-only |

### New hooks

```typescript
useAIDecisions(filters)    // GET /api/ai/decisions with filter state
useAgentStatus()           // seeds from REST, updates via WebSocket ai:agent_status
useLearningHistory(page)   // GET /api/ai/lessons, paginated
```

### Dashboard change

Additive **"AI & Agents"** tab — no existing panels removed or restructured.

---

## Test Coverage

- `StubProvider` analysis logic (all branches)
- `BaseAgent` restart + backoff behavior
- `RuleGate` pass/fail cases
- Each agent's `handle_message` logic
- `DecisionStore`, `LearningStore`, `EventStore` CRUD
- API endpoint responses + filter combinations
- Watchdog stale-heartbeat detection
- Cleanup endpoint: confirm=false rejected, confirm=true executes

---

## Implementation Order

1. Schemas (`app/ai/schemas/`)
2. Provider adapter (`app/ai/providers/`)
3. Rule gate (`app/ai/rule_gate.py`)
4. Persistence stores + DB tables (`app/ai/persistence/`)
5. BaseAgent + AgentManager (`app/ai/agents/base.py`, `app/ai/manager.py`)
6. Five agents (`market_scanner`, `strategy`, `risk`, `execution`, `learning`)
7. API router (`app/api/ai.py`)
8. Wire into `main.py` lifespan + `api/router.py`
9. Frontend components + hooks
10. Tests
11. Git commit
