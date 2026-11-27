#!/usr/bin/env bash
# Cine Platform V2 — Development startup
docker compose --profile dev down --remove-orphans && 
docker compose --profile dev up -d --build &&
docker compose --profile dev rm -sfv frontend-dev && 
docker compose --profile dev build --no-cache frontend-dev && 
docker compose --profile dev up -d frontend-dev
