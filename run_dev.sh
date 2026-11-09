#!/usr/bin/env bash
# Cine Platform V2 — Development startup
docker compose --env-file .env.dev --profile dev down --remove-orphans
docker compose --env-file .env.dev --profile dev up -d