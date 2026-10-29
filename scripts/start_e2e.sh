#!/bin/bash
# Levantar entorno E2E para Fase 9: postgres + oauth2-mock + backend + frontend.
# Todo en localhost. Reproducible en clone limpio.
set -e

echo "==> Levantando postgres (Docker)..."
docker compose up -d postgres

echo "==> Esperando a postgres..."
for i in $(seq 1 30); do
  if docker compose exec postgres pg_isready -U cine_user -d cine_platform > /dev/null 2>&1; then
    echo "   postgres listo"
    break
  fi
  sleep 1
done

echo "==> Aplicando migraciones Alembic..."
export DATABASE_URL=postgresql://cine_user:e2e_pass@localhost:5432/cine_platform
alembic upgrade head 2>&1 | tail -3

echo "==> Levantando oauth2-mock (puerto 3000)..."
export OAUTH2_URL=http://localhost:3000/oauth2
nohup python tests/e2e/oauth2_mock.py > /tmp/oauth2-mock.log 2>&1 &
OAUTH2_PID=$!
echo "   oauth2-mock PID=$OAUTH2_PID"

echo "==> Levantando backend (puerto 5000)..."
export APP_ENV=development
export DATABASE_URL=postgresql://cine_user:e2e_pass@localhost:5432/cine_platform
export OAUTH2_URL=http://localhost:3000/oauth2
export OAUTH2_CLIENT_ID=dev-client-id
export OAUTH2_CLIENT_SECRET=dev-client-secret
export CORS_ALLOWED_ORIGINS=http://localhost:3001
export SECRET_KEY=e2e-secret-key-for-testing-only
export ACCESS_TOKEN_TTL_MINUTES=1
export REFRESH_TOKEN_TTL_DAYS=7
export COOKIE_SECURE=False
export COOKIE_SAMESITE=Lax
nohup uvicorn server:app --host 0.0.0.0 --port 5000 > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo "   backend PID=$BACKEND_PID"

echo "==> Esperando a que el backend responda..."
for i in $(seq 1 30); do
  if curl -sf http://localhost:5000/health > /dev/null 2>&1; then
    echo "   backend listo"
    break
  fi
  sleep 1
done

echo "==> Levantando frontend (puerto 3001)..."
cd frontend
export NEXT_PUBLIC_API_URL=http://localhost:5000/api/v1
nohup npm run dev > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

echo "==> Esperando a que el frontend responda..."
for i in $(seq 1 30); do
  if curl -sf http://localhost:3001 > /dev/null 2>&1; then
    echo "   frontend listo"
    break
  fi
  sleep 1
done

echo ""
echo "=============================================="
echo "  ENTORNO E2E LISTO"
echo "  Backend:      http://localhost:5000"
echo "  Frontend:     http://localhost:3001"
echo "  OAuth2 mock:  http://localhost:3000/oauth2"
echo "  Postgres:     localhost:5432"
echo "  PIDs: oauth2=$OAUTH2_PID backend=$BACKEND_PID frontend=$FRONTEND_PID"
echo "  SECRET_KEY=e2e-secret-key-for-testing-only"
echo "  ACCESS_TOKEN_TTL_MINUTES=1"
echo "=============================================="
echo ""
echo "Para detener: ./scripts/stop_e2e.sh"
