# Tests

Guía operativa de las tres suites del proyecto. Verificado el **2026-11-01**.

| Suite | Ubicación | Comando |
|-------|-----------|---------|
| Backend (pytest) | `tests/unit`, `tests/integration`, `tests/e2e` | `python3 -m pytest -q` |
| Frontend unit (vitest) | `frontend/src/**/*.test.tsx` | `npx vitest run --pool=forks` |
| E2E (Playwright) | `frontend/e2e` | `npx playwright test` |

## Backend

Los tests de integración usan **PostgreSQL real**, no SQLite. `tests/conftest.py`
crea el esquema una vez por sesión y cada test corre en su propia transacción con
rollback al final.

Requisitos:

1. Un PostgreSQL accesible.
2. Una base **vacía y dedicada**. No reutilizar la base del entorno E2E, que
   contiene el seed.

```bash
# Base limpia antes de cada ejecución completa
psql -U cine_user -d postgres \
  -c "DROP DATABASE IF EXISTS cine_platform_test;" \
  -c "CREATE DATABASE cine_platform_test;"

DATABASE_URL=postgresql://cine_user:cine_pass@localhost:5436/cine_platform_test \
  python3 -m pytest -q
```

### Base limpia frente a base con seed

`tests/conftest.py` asume que la base no tiene datos. La base del entorno E2E
(`cine_platform`, puerto 5436) sí los tiene. Si la usas para la suite backend,
fallan los tests de paginación (4) porque el conteo total no coincide. **No es
una regresión**: es la base equivocada.

## Frontend unit

```bash
cd frontend
npx vitest run --pool=forks
```

En este entorno, el pool por defecto de Vitest se cuelga. Usar `--pool=forks`.

## Tipos de API

`src/types/api.ts` es generado desde el OpenAPI del backend; no editarlo a mano.

```bash
# 1. En la raíz: exportar el esquema
python3 scripts/export_openapi.py

# 2. En frontend: regenerar tipos y verificar
npm run types:api
npm run typecheck
```

`openapi.json` y `src/types/api.ts` están versionados. CI falla si alguno deja de
coincidir con el código. Los alias de dominio (`Movie`, `Comment`, `User`, ...)
viven en `src/types/domain.ts`.

## E2E (Playwright)

### Arrancar el entorno

```bash
./scripts/start_e2e.sh
```

Es idempotente: detiene lo previo y vuelve a levantar. Servicios:

| Servicio | URL |
|----------|-----|
| Frontend | http://localhost:3001 |
| Backend | http://localhost:5000 |
| OAuth2 mock | http://localhost:9999/oauth2 |
| PostgreSQL | localhost:5436 (`cine_platform`) |

El script aplica migraciones Alembic y ejecuta `scripts/seed_e2e.py`.

### Usuarios disponibles

El seed crea tres usuarios, sin contraseña:

| Usuario | Email | Rol |
|---------|-------|-----|
| ana | ana@example.com | `ROLE_USER` |
| otro | otro@example.com | `ROLE_USER` |
| admin | admin@example.com | `ROLE_ADMIN` |

Los E2E no hacen login por formulario. `frontend/e2e/auth.setup.ts` firma JWTs
directamente con el `SECRET_KEY` del entorno E2E y guarda
`e2e/.auth/{ana,otro,admin}.json`; cada test los reutiliza con
`test.use({ storageState: ... })`.

Para probar el login manual en el navegador, el OAuth2 mock elige el perfil con
el parámetro `sub` del authorize:

| `sub` | Usuario |
|-------|---------|
| `oauth-user-1` (por defecto) | ana@example.com |
| `oauth-user-2` | otro@example.com |
| `oauth-admin` | admin@example.com |

### Parar el entorno

```bash
./scripts/stop_e2e.sh
```

### Ejecutar

```bash
cd frontend
npx playwright test
```

Skipped esperados (6, todos en el proyecto `mobile`): los flujos de
administración son desktop-only por decisión de producto, y la navegación por
sidebar se sustituye por menú hamburguesa en mobile.

## Errores habituales

- **`pytest` con 4 fallos de paginación**: estás apuntando a la base con seed.
  Usa `cine_platform_test`.
- **Cambios de backend no se reflejan en E2E**: `start_e2e.sh` levanta uvicorn
  **sin** `--reload`. Reinicia el entorno.
- **Vitest se cuelga**: falta `--pool=forks`.
- **`redirect_uri` inválido en el mock**: el mock solo acepta
  `http://localhost:3001/auth/callback`.
