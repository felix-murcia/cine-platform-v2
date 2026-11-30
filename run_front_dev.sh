#!/usr/bin/env bash
# Reconstruye solo el frontend de desarrollo, con ./run_dev.sh ya levantado.
cd "$(dirname "$0")"
compose() {
  docker compose --env-file .env.dev --profile dev "$@"
}

# Se elimina el contenedor para que tome las dependencias de la imagen nueva.
compose rm -sf frontend-dev &&
compose up -d --build --no-deps frontend-dev
