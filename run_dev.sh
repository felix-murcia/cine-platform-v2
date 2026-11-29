#!/usr/bin/env bash
# Cine Platform V2 — Development startup
cd "$(dirname "$0")"
compose() {
  docker compose --env-file .env.dev --profile dev "$@"
}

compose down --remove-orphans && 
compose up -d --build &&
compose rm -sf frontend-dev && 
compose build --no-cache frontend-dev && 
compose up -d frontend-dev
