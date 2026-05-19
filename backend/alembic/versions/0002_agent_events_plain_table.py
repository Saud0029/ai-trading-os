"""Replace partitioned agent_events with plain indexed table.

Drops the RANGE-partitioned agent_events table (and all monthly child
partitions via CASCADE) and creates a simple indexed table. This
eliminates the startup deadlock caused by concurrent DDL inside INSERT
transactions.

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-19
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop the partitioned table and all monthly child partitions (CASCADE).
    # On existing databases with agent_events_2026_05 etc., CASCADE removes them.
    # On fresh databases 0001 does not create agent_events, so IF EXISTS is safe.
    op.execute("DROP TABLE IF EXISTS agent_events CASCADE")

    op.create_table(
        "agent_events",
        sa.Column("event_id", sa.Text(), primary_key=True),
        sa.Column("agent_name", sa.Text(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("payload", JSONB(), nullable=False),
        sa.Column("correlation_id", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    op.create_index(
        "idx_agent_events_created_at", "agent_events", ["created_at"],
        postgresql_ops={"created_at": "DESC"},
    )
    op.create_index(
        "idx_agent_events_agent_name", "agent_events", ["agent_name", "created_at"],
        postgresql_ops={"created_at": "DESC"},
    )
    op.create_index(
        "idx_agent_events_correlation", "agent_events", ["correlation_id"]
    )
    op.create_index(
        "idx_agent_events_type", "agent_events", ["event_type", "created_at"],
        postgresql_ops={"created_at": "DESC"},
    )


def downgrade() -> None:
    op.drop_table("agent_events")

    # Recreate the partitioned structure (without data or child partitions).
    # This satisfies migration reversibility; child partitions are not recreated.
    op.execute("""
        CREATE TABLE agent_events (
            event_id       TEXT        NOT NULL,
            agent_name     TEXT        NOT NULL,
            event_type     TEXT        NOT NULL,
            payload        JSONB       NOT NULL,
            correlation_id TEXT        NOT NULL,
            created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
        ) PARTITION BY RANGE (created_at)
    """)
