#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
mkdir -p backups
file="backups/crm-$(date -u +%Y%m%dT%H%M%S)-$$.dump"
docker compose --env-file .env -f docker-compose.yml exec -T db \
  sh -c 'pg_dump -U postgres -d "$POSTGRES_DB" -Fc' > "$file.tmp"
test -s "$file.tmp"
mv "$file.tmp" "$file"
printf 'Backup saved: %s\n' "$file"
