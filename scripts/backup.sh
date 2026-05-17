#!/usr/bin/env bash
# Backup PostgreSQL + Redis to $BACKUP_DIR/<timestamp>/
# Usage: BACKUP_DIR=/backups bash scripts/backup.sh

set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/$TIMESTAMP"

POSTGRES_HOST="${POSTGRES_HOST:-localhost}"
POSTGRES_USER="${POSTGRES_USER:-trading}"
POSTGRES_PASSWORD="${POSTGRES_PASSWORD:-trading}"
POSTGRES_DB="${POSTGRES_DB:-trading}"
REDIS_HOST="${REDIS_HOST:-localhost}"
REDIS_PORT="${REDIS_PORT:-6379}"

mkdir -p "$BACKUP_PATH"

echo "[backup] Starting backup at $TIMESTAMP"

# PostgreSQL
echo "[backup] Dumping PostgreSQL..."
PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
  -h "$POSTGRES_HOST" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --format=custom \
  --file="$BACKUP_PATH/db.dump"
echo "[backup] PostgreSQL dump complete: $BACKUP_PATH/db.dump"

# Redis
echo "[backup] Triggering Redis BGSAVE..."
redis-cli -h "$REDIS_HOST" -p "$REDIS_PORT" BGSAVE
sleep 3

# Copy Redis dump if accessible via Docker
REDIS_CONTAINER=$(docker ps --filter "name=redis" --format "{{.ID}}" 2>/dev/null | head -1)
if [ -n "$REDIS_CONTAINER" ]; then
  docker cp "$REDIS_CONTAINER:/data/dump.rdb" "$BACKUP_PATH/redis.rdb" 2>/dev/null && \
    echo "[backup] Redis snapshot: $BACKUP_PATH/redis.rdb" || \
    echo "[backup] Redis RDB copy skipped (not in Docker context)"
else
  echo "[backup] Redis RDB copy skipped (no Docker container found)"
fi

echo "[backup] Done: $BACKUP_PATH"
