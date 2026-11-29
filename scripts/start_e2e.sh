#!/bin/bash
# Levantar entorno E2E para Fase 9: postgres + oauth2-mock + backend + frontend.
# Todo en localhost. Reproducible en clone limpio.
# Idempotente: se puede ejecutar varias veces; detiene lo previo antes de levantar.
set -eo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# Direcciones de la aplicación (ADR-032); los export de abajo mandan sobre ellas.
set -a
. "$REPO_ROOT/.env.e2e.example"
set +a

E2E_POSTGRES_PORT=5436
E2E_OAUTH2_PORT=9999
E2E_BACKEND_PORT=5000
E2E_FRONTEND_PORT=3001
E2E_SECRET_KEY="e2e-session-secret-key-change-in-ci"

echo "==> Deteniendo entorno E2E previo (idempotencia)..."
"$SCRIPT_DIR/stop_e2e.sh" > /dev/null 2>&1 || true

echo "==> Levantando postgres (Docker, puerto $E2E_POSTGRES_PORT)..."
docker run -d --name cine-e2e-postgres \
  -e POSTGRES_DB=cine_platform \
  -e POSTGRES_USER=cine_user \
  -e POSTGRES_PASSWORD=cine_pass \
  -p "${E2E_POSTGRES_PORT}:5432" \
  postgres:16-alpine > /dev/null 2>&1

echo "==> Esperando a postgres..."
for i in $(seq 1 30); do
  if docker exec cine-e2e-postgres pg_isready -U cine_user -d cine_platform > /dev/null 2>&1; then
    echo "   postgres listo (puerto $E2E_POSTGRES_PORT)"
    break
  fi
  sleep 1
done

echo "==> Aplicando migraciones Alembic contra PostgreSQL real..."
export DATABASE_URL="postgresql://cine_user:cine_pass@localhost:${E2E_POSTGRES_PORT}/cine_platform"
export MOVIES_FOLDER="$REPO_ROOT/tests/fixtures/movies"
cd "$REPO_ROOT"
alembic upgrade head 2>&1 | tail -3

echo "==> Ejecutando seed E2E (pelicula de prueba para streaming)..."
export DATABASE_URL="postgresql://cine_user:cine_pass@localhost:${E2E_POSTGRES_PORT}/cine_platform"
export MOVIES_FOLDER="$REPO_ROOT/tests/fixtures/movies"
python3 "$REPO_ROOT/scripts/seed_e2e.py" 2>&1 | tail -3

echo "==> Levantando oauth2-mock (puerto $E2E_OAUTH2_PORT)..."
export OAUTH2_URL="http://localhost:${E2E_OAUTH2_PORT}/oauth2"
export PUBLIC_OAUTH2_URL="http://localhost:${E2E_OAUTH2_PORT}/oauth2"
export OAUTH2_REDIRECT_URI="http://localhost:${E2E_FRONTEND_PORT}/api/v1/users/auth/callback"
export OAUTH2_CLIENT_ID=dev-client-id
export OAUTH2_CLIENT_SECRET=dev-client-secret
nohup python3 tests/e2e/oauth2_mock.py --port "$E2E_OAUTH2_PORT" > /tmp/oauth2-mock.log 2>&1 &
OAUTH2_PID=$!
echo "   oauth2-mock PID=$OAUTH2_PID (puerto $E2E_OAUTH2_PORT)"

echo "==> Levantando backend (puerto $E2E_BACKEND_PORT)..."
export APP_ENV=development
export DATABASE_URL="postgresql://cine_user:cine_pass@localhost:${E2E_POSTGRES_PORT}/cine_platform"
export MOVIES_FOLDER="$REPO_ROOT/tests/fixtures/movies"
export SECRET_KEY="$E2E_SECRET_KEY"
export ACCESS_TOKEN_TTL_MINUTES=1
export REFRESH_TOKEN_TTL_DAYS=7
export COOKIE_SECURE=False
export COOKIE_SAMESITE=Lax
export CORS_ALLOWED_ORIGINS=http://localhost:$E2E_FRONTEND_PORT
nohup uvicorn server:app --host localhost --port "$E2E_BACKEND_PORT" > /tmp/backend.log 2>&1 &
BACKEND_PID=$!
echo "   backend PID=$BACKEND_PID (puerto $E2E_BACKEND_PORT)"

echo "==> Esperando a que el backend responda..."
for i in $(seq 1 30); do
  if curl -sf "http://localhost:${E2E_BACKEND_PORT}/health" > /dev/null 2>&1; then
    echo "   backend listo"
    break
  fi
  sleep 1
done

echo "==> Levantando frontend (puerto $E2E_FRONTEND_PORT)..."
cd "$REPO_ROOT/frontend"
# NEXT_PUBLIC_API_URL no se define: api.ts usa /api/v1 (relativo) y el
# middleware de Next.js lo proxyea al backend (:5000) reenviando cookies.
export BACKEND_URL="http://localhost:$E2E_BACKEND_PORT"
export PORT="$E2E_FRONTEND_PORT"
nohup npm run dev > /tmp/frontend.log 2>&1 &
FRONTEND_PID=$!
cd "$REPO_ROOT"

echo "==> Esperando a que el frontend responda..."
for i in $(seq 1 30); do
  if curl -sf "http://localhost:${E2E_FRONTEND_PORT}" > /dev/null 2>&1; then
    echo "   frontend listo"
    break
  fi
  sleep 1
done

echo ""
echo "=============================================="
echo "  ENTORNO E2E LISTO (idempotente)"
echo "  Backend:      http://localhost:${E2E_BACKEND_PORT}"
echo "  Frontend:     http://localhost:${E2E_FRONTEND_PORT}"
echo "  OAuth2 mock:  http://localhost:${E2E_OAUTH2_PORT}/oauth2"
echo "  Postgres:     localhost:${E2E_POSTGRES_PORT}"
echo "  SECRET_KEY:   $E2E_SECRET_KEY  (especifico de E2E, no es el de .env)"
echo "  ACCESS_TOKEN_TTL_MINUTES=1"
echo "=============================================="
echo ""
echo "Para detener: ./scripts/stop_e2e.sh"
