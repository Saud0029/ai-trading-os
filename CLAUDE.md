# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Project Identity

**AI Trading OS** — a production-grade algorithmic trading platform with AI-assisted analysis. Not a prototype. Every phase must be built to run in production.

---

## Non-Negotiable Rules

- AI **analyzes and assists** only. AI **never executes trades directly**.
- Paper trading first. Live trading is enabled later by flipping `MODE` — no rebuild required.
- API keys and secrets go in `.env` only. Never hardcode credentials anywhere.
- Each strategy is fully isolated — no shared mutable state between strategies.
- Stop after completing each phase and wait for explicit approval before proceeding.

---

## Execution Flow

Every trade follows this exact pipeline — no shortcuts:

```
Strategy Signal → AI Analysis → Rule Validation → Risk Check → Execution → Logging/Learning
```

---

## MODE Flag

The system must support two modes configured via environment variable:

```
MODE=paper   # Binance Testnet, simulated fills
MODE=live    # Real exchange, real funds — requires explicit operator confirmation
```

Switching from `paper` to `live` changes only the exchange connection and order router. All strategy, risk, and logging logic is identical.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | FastAPI + async/await throughout |
| Frontend | React + TypeScript + Vite + Tailwind CSS |
| Database | PostgreSQL (persistent state) + Redis (cache, pub/sub, order queue) |
| Trading | ccxt library, Binance Testnet for paper mode |
| Infra | Docker + docker-compose, target deployment on Hetzner |
| Secrets | `.env` file via `python-dotenv` / environment injection |

---

## Architecture

### Backend (`/backend`)

- **FastAPI** with `async` handlers throughout — no sync blocking calls on the event loop.
- **Modular structure**: each domain (strategies, orders, risk, ai, logging) is its own package.
- **Strategy isolation**: each strategy lives in its own module, registers via a registry pattern, and cannot import from other strategy modules.
- **AI layer**: wraps LLM/model calls, returns structured analysis objects. The execution layer consumes analysis but makes the final decision via rule + risk checks.
- **Risk engine**: runs synchronously before every order is dispatched. Rejects if any limit is breached.
- **ccxt integration**: abstracted behind an exchange adapter so swapping exchanges requires only adapter changes.

### Frontend (`/frontend`)

- React + TypeScript, bootstrapped with Vite.
- Tailwind CSS — **premium dark institutional style** (think Bloomberg terminal aesthetics, not consumer crypto app).
- All API calls go through a typed client layer — no raw `fetch` scattered in components.
- Dashboard is the primary view: real-time P&L, open positions, strategy status, AI analysis feed, risk metrics.

### Database

- PostgreSQL: trade history, strategy config, risk rules, AI analysis records.
- Redis: live price feeds (pub/sub), order queue, session cache, rate-limit counters.

### Docker

- `docker-compose.yml` must bring up the full stack: backend, frontend (dev server or nginx), postgres, redis.
- Secrets injected via `.env` — compose file references `${VAR}` only.
- Built for Hetzner VPS deployment — no cloud-provider-specific dependencies.

---

## Development Commands

> Run these from the repo root unless noted.

### Backend

```bash
# Install dependencies
cd backend && pip install -r requirements.txt

# Run dev server
uvicorn app.main:app --reload --port 8000

# Run all tests
pytest

# Run a single test file
pytest tests/test_risk_engine.py

# Run a single test by name
pytest tests/test_risk_engine.py::test_position_limit_breach

# Lint
ruff check .

# Type check
mypy app/
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Dev server
npm run dev

# Build for production
npm run build

# Type check
npm run typecheck

# Lint
npm run lint
```

### Docker

```bash
# Full stack up
docker-compose up --build

# Detached
docker-compose up -d

# Tear down (preserves volumes)
docker-compose down

# Tear down + wipe volumes
docker-compose down -v
```

---

## Environment Variables

All secrets and runtime config live in `.env` (never committed). A `.env.example` must be kept up to date with all required keys and placeholder values.

Key variables:

```
MODE=paper                        # paper | live
BINANCE_API_KEY=
BINANCE_API_SECRET=
BINANCE_TESTNET=true              # set false only in live mode
DATABASE_URL=postgresql://...
REDIS_URL=redis://localhost:6379
AI_API_KEY=                       # LLM provider key
```

---

## Phase Discipline

Development is phase-gated. Claude must:

1. Complete the current phase fully.
2. Stop and present a summary for operator review.
3. Wait for explicit "approved, proceed to phase N" before writing any phase-N code.

Do not speculatively scaffold future phases.
