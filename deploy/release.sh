#!/usr/bin/env bash
# Run only from this project's root on the configured server.
set -euo pipefail
cd "$(dirname "$0")/.."
image=${1:?Pass an immutable ghcr.io/...:commit-sha image}
[[ "$image" =~ ^ghcr\.io/[a-z0-9._/-]+:[a-f0-9]{40}$ ]] || exit 2
exec 9>.deploy.lock
flock -n 9 || { echo 'Another deploy is running'; exit 1; }
export APP_IMAGE="$image"
dc=(docker compose --env-file .env -f docker-compose.yml)
"${dc[@]}" config --quiet
previous=$("${dc[@]}" ps -q backend | xargs -r docker inspect --format '{{.Config.Image}}')
"${dc[@]}" pull backend migrate
"${dc[@]}" up -d --wait db
bash deploy/backup.sh
"${dc[@]}" run --rm migrate
if ! "${dc[@]}" up -d --no-deps --wait --wait-timeout 90 backend; then
  if [[ -n "$previous" ]]; then
    export APP_IMAGE="$previous"
    "${dc[@]}" up -d --no-deps --wait backend
    echo 'Previous application image restored; database was not downgraded.'
  fi
  exit 1
fi
umask 077
printf 'APP_IMAGE=%s\n' "$image" > deployment.env.tmp
mv deployment.env.tmp deployment.env
echo 'Backend healthy. Verify the HTTPS domain as well.'
