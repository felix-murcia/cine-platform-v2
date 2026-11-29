#!/bin/sh
# Entrypoint del backend en Docker.
#
# Aplica las migraciones Alembic antes de servir. Sin esto, una base nueva
# arranca sin tablas y la primera peticion falla (R-08).
set -e

echo "==> Aplicando migraciones (alembic upgrade head)"
alembic upgrade head

# Permite `docker compose run backend pytest ...` o cualquier comando puntual
# (el ENTRYPOINT no debe forzar uvicorn cuando se pasan argumentos).
if [ "$#" -gt 0 ]; then
    exec "$@"
fi

echo "==> Arrancando uvicorn en :5000"
exec uvicorn server:app --host "${SERVER_HOST:?}" --port 5000
