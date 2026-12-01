#!/usr/bin/env bash
# Cine Platform V2 — Production startup
set -euo pipefail
cd "$(dirname "$0")"

compose() {
  docker compose --env-file .env.prod -f docker-compose.prod.yml "$@"
}

# Un disco lleno durante el despliegue tumba PostgreSQL.
min_free_gb=10
docker_root="$(docker info -f '{{.DockerRootDir}}')"
free_gb="$(df -BG --output=avail "$docker_root" | tail -n 1 | tr -dc '0-9')"
if ((free_gb < min_free_gb)); then
  echo "Espacio insuficiente en $docker_root: ${free_gb} GB libres," \
    "se necesitan ${min_free_gb} GB." >&2
  exit 1
fi

compose config -q
compose build
compose up -d --wait postgres redis
./scripts/ensure_prod_db_role.sh | compose exec -T postgres \
  psql -q -v ON_ERROR_STOP=1 -U cine_user -d cine_platform
compose up -d --wait --remove-orphans
# Solo imágenes sin etiqueta: cada construcción deja las anteriores.
docker image prune -f
