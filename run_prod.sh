#!/usr/bin/env bash
# Cine Platform V2 — Production startup
docker compose --env-file .env.dev --profile prod down --remove-orphans
docker compose --env-file .env.dev --profile prod up -d