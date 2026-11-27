#!/usr/bin/env bash
# Cine Platform V2 — Production startup
set -euo pipefail
cd "$(dirname "$0")"

compose() {
  docker compose --env-file .env.prod -f docker-compose.prod.yml "$@"
}

compose config -q
compose build
compose up -d --wait postgres redis
./scripts/ensure_prod_db_role.sh | compose exec -T postgres \
  psql -q -v ON_ERROR_STOP=1 -U cine_user -d cine_platform
compose up -d --wait --remove-orphans
