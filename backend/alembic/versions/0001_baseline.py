"""Baseline schema — all ORM tables for phases 1-11.

Revision ID: 0001
Revises:
Create Date: 2026-05-19
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, UUID

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── trades ────────────────────────────────────────────────────────────────
    op.create_table(
        "trades",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("entry_price", sa.Numeric(24, 8), nullable=False),
        sa.Column("exit_price", sa.Numeric(24, 8), nullable=True),
        sa.Column("quantity", sa.Numeric(24, 8), nullable=False),
        sa.Column("stop_loss", sa.Numeric(24, 8), nullable=True),
        sa.Column("take_profit", sa.Numeric(24, 8), nullable=True),
        sa.Column("realized_pnl", sa.Numeric(24, 8), nullable=True),
        sa.Column("commission", sa.Numeric(24, 8), nullable=False, server_default="0"),
        sa.Column("mode", sa.String(10), nullable=False, server_default="paper"),
        sa.Column("strategy_id", sa.String(50), nullable=True),
        sa.Column("opened_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_trades_symbol", "trades", ["symbol"])
    op.create_index("ix_trades_status", "trades", ["status"])
    op.create_index("ix_trades_mode", "trades", ["mode"])

    # ── positions ─────────────────────────────────────────────────────────────
    op.create_table(
        "positions",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("symbol", sa.String(20), nullable=False, unique=True),
        sa.Column("side", sa.String(10), nullable=False),
        sa.Column("quantity", sa.Numeric(24, 8), nullable=False),
        sa.Column("avg_entry_price", sa.Numeric(24, 8), nullable=False),
        sa.Column("current_price", sa.Numeric(24, 8), nullable=False),
        sa.Column(
            "unrealized_pnl",
            sa.Numeric(24, 8),
            nullable=False,
            server_default="0",
        ),
        sa.Column(
            "realized_pnl",
            sa.Numeric(24, 8),
            nullable=False,
            server_default="0",
        ),
        sa.Column("mode", sa.String(10), nullable=False, server_default="paper"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_positions_symbol", "positions", ["symbol"])

    # ── ohlcv_bars ────────────────────────────────────────────────────────────
    op.create_table(
        "ohlcv_bars",
        sa.Column("id", sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("timeframe", sa.String(5), nullable=False),
        sa.Column("open_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("open", sa.Numeric(18, 8), nullable=False),
        sa.Column("high", sa.Numeric(18, 8), nullable=False),
        sa.Column("low", sa.Numeric(18, 8), nullable=False),
        sa.Column("close", sa.Numeric(18, 8), nullable=False),
        sa.Column("volume", sa.Numeric(18, 8), nullable=False),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("is_partial", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "ingestion_time",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "symbol",
            "timeframe",
            "open_time",
            name="uq_ohlcv_symbol_timeframe_open_time",
        ),
    )
    op.create_index(
        "idx_ohlcv_lookup", "ohlcv_bars", ["symbol", "timeframe", "open_time"]
    )

    # ── strategy_instances ────────────────────────────────────────────────────
    op.create_table(
        "strategy_instances",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("strategy_id", sa.String(120), nullable=False, unique=True),
        sa.Column("impl", sa.String(50), nullable=False),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("state", sa.String(20), nullable=False, server_default="stopped"),
        sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("mode", sa.String(10), nullable=False, server_default="paper"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_strategy_instances_strategy_id", "strategy_instances", ["strategy_id"]
    )

    # ── backtest_runs ─────────────────────────────────────────────────────────
    op.create_table(
        "backtest_runs",
        sa.Column(
            "id",
            UUID(as_uuid=True),
            primary_key=True,
            server_default=sa.text("gen_random_uuid()"),
        ),
        sa.Column("run_name", sa.String(100), nullable=True),
        sa.Column(
            "tags",
            JSONB(),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("run_type", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("config", JSONB(), nullable=False),
        sa.Column("run_version", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("metrics", JSONB(), nullable=True),
        sa.Column("equity_curve", JSONB(), nullable=True),
        sa.Column("trades", JSONB(), nullable=True),
        sa.Column("sweep_results", JSONB(), nullable=True),
        sa.Column("walk_forward_windows", JSONB(), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index("ix_backtest_runs_run_type", "backtest_runs", ["run_type"])
    op.create_index("ix_backtest_runs_status", "backtest_runs", ["status"])
    op.create_index("ix_backtest_runs_created_at", "backtest_runs", ["created_at"])

    # ── ai_decisions ──────────────────────────────────────────────────────────
    op.create_table(
        "ai_decisions",
        sa.Column("decision_id", sa.String(36), primary_key=True),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("symbol", sa.String(20), nullable=False),
        sa.Column("strategy_name", sa.String(50), nullable=False),
        sa.Column("signal_direction", sa.String(10), nullable=False),
        sa.Column("recommendation", sa.String(10), nullable=False),
        sa.Column("confidence_score", sa.Float(), nullable=False),
        sa.Column("reasoning", sa.Text(), nullable=False),
        sa.Column("risk_flags", JSONB(), nullable=False),
        sa.Column("provider", sa.String(20), nullable=False),
        sa.Column("latency_ms", sa.Float(), nullable=False),
        sa.Column("ai_metadata", JSONB(), nullable=False),
        sa.Column("market_condition", JSONB(), nullable=False),
        sa.Column("indicator_snapshot", JSONB(), nullable=False),
        sa.Column("rule_gate_passed", sa.Boolean(), nullable=False),
        sa.Column("risk_engine_passed", sa.Boolean(), nullable=True),
        sa.Column(
            "executed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("ai_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "ix_ai_decisions_correlation_id", "ai_decisions", ["correlation_id"]
    )
    op.create_index("ix_ai_decisions_symbol", "ai_decisions", ["symbol"])
    op.create_index(
        "ix_ai_decisions_recommendation", "ai_decisions", ["recommendation"]
    )

    # ── ai_lessons ────────────────────────────────────────────────────────────
    op.create_table(
        "ai_lessons",
        sa.Column("lesson_id", sa.String(36), primary_key=True),
        sa.Column("correlation_id", sa.String(36), nullable=False),
        sa.Column("pattern", sa.Text(), nullable=False, unique=True),
        sa.Column("occurrences", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "avg_pnl_impact",
            sa.Float(),
            nullable=False,
            server_default="0.0",
        ),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ai_lessons")
    op.drop_table("ai_decisions")
    op.drop_table("backtest_runs")
    op.drop_table("strategy_instances")
    op.drop_table("ohlcv_bars")
    op.drop_table("positions")
    op.drop_table("trades")
