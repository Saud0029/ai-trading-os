"""Integration test: verify migration 0002 upgrade → downgrade → upgrade cycle.

Requires Docker Postgres running at DATABASE_URL. Run with:
    pytest tests/test_migrations_integration.py -v -m integration

Skipped automatically if DB is unreachable.
"""
import subprocess
import sys

import pytest

_REPO = r"c:\Users\User\OneDrive\سطح المكتب\ai-trading-os"
_PSQL = ["docker", "compose", "exec", "-T", "postgres", "psql", "-U", "trading", "-d", "trading"]


def _alembic_in_docker(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", "compose", "exec", "-T", "backend", "alembic"] + list(args),
        capture_output=True,
        text=True,
        cwd=_REPO,
    )


def _check_relkind(expected: str, label: str) -> None:
    check = subprocess.run(
        _PSQL + ["-t", "-c", "SELECT relkind FROM pg_class WHERE relname = 'agent_events'"],
        capture_output=True,
        text=True,
        timeout=15,
        cwd=_REPO,
    )
    assert check.returncode == 0, f"DB check failed: {check.stderr}"
    got = check.stdout.strip()
    assert got == expected, (
        f"After {label}: expected relkind={expected!r}, got {got!r}"
    )


def _db_reachable() -> bool:
    result = subprocess.run(
        _PSQL + ["-c", "SELECT 1"],
        capture_output=True,
        text=True,
        timeout=10,
        cwd=_REPO,
    )
    return result.returncode == 0


@pytest.mark.integration
class TestMigrationRoundtrip:
    def test_upgrade_to_head(self) -> None:
        if not _db_reachable():
            pytest.skip("Docker Postgres not reachable")

        result = _alembic_in_docker("upgrade", "head")
        assert result.returncode == 0, f"upgrade head failed:\n{result.stderr}"

    def test_current_is_0002_after_upgrade(self) -> None:
        if not _db_reachable():
            pytest.skip("Docker Postgres not reachable")

        result = _alembic_in_docker("current")
        assert result.returncode == 0
        output = result.stdout + result.stderr
        assert "0002" in output, f"Expected 0002 in current output:\n{output}"

    def test_agent_events_is_plain_table_not_partitioned(self) -> None:
        if not _db_reachable():
            pytest.skip("Docker Postgres not reachable")
        _check_relkind("r", "upgrade")

    def test_downgrade_removes_plain_table(self) -> None:
        if not _db_reachable():
            pytest.skip("Docker Postgres not reachable")

        result = _alembic_in_docker("downgrade", "-1")
        assert result.returncode == 0, f"downgrade -1 failed:\n{result.stderr}"
        _check_relkind("p", "downgrade")

    def test_upgrade_again_restores_plain_table(self) -> None:
        if not _db_reachable():
            pytest.skip("Docker Postgres not reachable")

        result = _alembic_in_docker("upgrade", "head")
        assert result.returncode == 0, f"second upgrade head failed:\n{result.stderr}"
        _check_relkind("r", "second upgrade")
