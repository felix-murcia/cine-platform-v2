#!/bin/bash
# Detener entorno E2E de Fase 9.
set -e

echo "==> Deteniendo frontend..."
pkill -f "next dev" 2>/dev/null || true

echo "==> Deteniendo backend..."
pkill -f "uvicorn server:app" 2>/dev/null || true

echo "==> Deteniendo oauth2-mock..."
pkill -f "tests/e2e/oauth2_mock.py" 2>/dev/null || true

echo "==> Deteniendo postgres (Docker)..."
docker compose stop postgres 2>/dev/null || true

echo "==> Limpiando base de datos E2E..."
rm -f e2e_test.db 2>/dev/null || true

echo "Entorno E2E detenido."
