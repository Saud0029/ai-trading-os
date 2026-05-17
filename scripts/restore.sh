#!/usr/bin/env bash
# Restore PostgreSQL from a backup directory.
# Usage: bash scripts/restore.sh /path/to/backup/20240101_120000

set -euo pipefail

BACKUP_PATH="${1:?Usage: restore.sh <backup-path>}"

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_USER="${POSTGRES_USER:-trading}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-trading}"
POSTGRES_DB="${POSTGRES_DB:-trading}"

if [ ! -f "$BACKUP_PATH/db.dump" ]; then
  echo "[restore] ERROR: $BACKUP_PATH/db.dump not found"
  exit 1
fi

echo "[restore] Restoring PostgreSQL from $BACKUP_PATH/db.dump..."
PGPASSWORD="$POSTGRES_PASSWORD" pg_restore \
  -h "$POSTGRES_HOST" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --clean \
  --if-exists \
  "$BACKUP_PATH/db.dump"

echo "[restore] PostgreSQL restore complete."

if [ -f "$BACKUP_PATH/redis.rdb" ]; then
  echo "[restore] Redis RDB found at $BACKUP_PATH/redis.rdb"
  echo "[restore] To restore Redis: stop redis, replace /data/dump.rdb, restart redis."
else
  echo "[restore] No Redis RDB in backup (skipping)."
fi
