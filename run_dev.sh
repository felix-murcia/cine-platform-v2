#!/usr/bin/env bash
# Cine Platform V2 — Development startup
docker compose --profile dev down --remove-orphans && 
docker compose --profile dev up -d --build
