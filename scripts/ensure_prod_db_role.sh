#!/usr/bin/env bash
# Imprime el SQL que crea o actualiza el rol de producción `cine_prod` con la
# contraseña de DATABASE_URL. Trabaja como `cine_user`, de modo que las tablas
# conservan su dueño y desarrollo sigue funcionando.
set -euo pipefail
env_file="${1:-.env.prod}"

password=$(sed -n 's#^DATABASE_URL=postgresql://cine_prod:\([A-Za-z0-9]\{24,\}\)@.*#\1#p' "$env_file")
if [ -z "$password" ]; then
  echo "$env_file: DATABASE_URL debe usar el usuario cine_prod y una contraseña alfanumérica de 24 caracteres o más" >&2
  exit 1
fi

cat <<SQL
SELECT 'CREATE ROLE cine_prod LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'cine_prod')\gexec
ALTER ROLE cine_prod PASSWORD '$password';
GRANT cine_user TO cine_prod;
ALTER ROLE cine_prod SET role = 'cine_user';
SQL
