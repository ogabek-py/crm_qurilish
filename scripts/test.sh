#!/usr/bin/env bash
# A separate Compose project owns the disposable TEST volume.
set -euo pipefail
cd "$(dirname "$0")/.."
export API_PORT=18012
project="crm-test-$(date +%s)-$$"
dc=(docker compose -p "$project" --env-file .env -f docker-compose.yml -f docker-compose.dev.yml)
trap '"${dc[@]}" down -v' EXIT
"${dc[@]}" config --quiet
"${dc[@]}" up -d --build --wait
"${dc[@]}" exec -T -e ENVIRONMENT=test backend pytest -q -p no:cacheprovider
