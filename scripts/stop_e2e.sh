#!/bin/bash
# Detener entorno E2E de Fase 9.
# Detiene frontend, backend, oauth2-mask y el contenedor de postgres cine-e2e-postgres.
set -e

echo "==> Deteniendo frontend..."
pkill -f "next dev" 2>/dev/null || true

echo "==> Deteniendo backend..."
pkill -f "uvicorn server:app" 2>/dev/null || true

echo "==> Deteniendo oauth2-mock..."
pkill -f "tests/e2e/oauth2_mock.py" 2>/dev/null || true

echo "==> Deteniendo y eliminando contenedor postgres E2E..."
docker stop cine-e2e-postgres > /dev/null 2>&1 || true
docker rm cine-e2e-postgres > /dev/null 2>&1 || true

echo "==> Limpiando base de datos E2E..."
rm -f e2e_test.db 2>/dev/null || true

echo "Entorno E2E detenido."
