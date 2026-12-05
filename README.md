# Cine Platform V2

Plataforma multimedia con arquitectura hexagonal.

- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL y Redis (`server.py`, `src/`).
- Frontend: Next.js, React y TypeScript (`frontend/`).
- Arquitectura: `docs/ARCHITECTURE.md` y `docs/adr/`.
- Composición de dependencias: `src/bootstrap/`.
- Pruebas: `pytest` en la raíz y `npm test` en `frontend/`.

---

## Arranque con Docker

| Entorno | Comando | Compose | Variables |
|---------|---------|---------|-----------|
| Desarrollo | `./run_dev.sh` | `docker-compose.yml` | `.env.dev` |
| Producción | `./run_prod.sh` | `docker-compose.prod.yml` | `.env.prod` |

Ambos usan el mismo proyecto, el puerto `3003` y el mismo volumen de PostgreSQL:
arrancar uno sustituye al otro. **Nunca `docker compose down -v`.**
`./run_front_dev.sh` reconstruye solo el frontend, con desarrollo ya levantado.

Producción usa el rol `cine_prod`, que `run_prod.sh` crea o actualiza con la
contraseña de `DATABASE_URL`. `.env.prod` necesita secretos propios
(`SECRET_KEY`, `JWT_SECRET_KEY`, `STREAM_SIGNING_KEY`, `OAUTH2_CLIENT_SECRET`) y
`CORS_ALLOWED_ORIGINS`.

## Documentación

| Carpeta o fichero | Contenido |
|---|---|
| `docs/ARCHITECTURE.md`, `docs/architecture/`, `docs/adr/` | Arquitectura y decisiones |
| `docs/domain/`, `docs/mvp/`, `docs/MVP.md` | Dominio y alcance |
| `docs/design/` | Diseños aprobados |
| `docs/api/`, `docs/security/`, `docs/observability/` | API, seguridad y observabilidad |
| `docs/audits/`, `docs/planes/`, `docs/OPEN_RISKS.md` | Auditorías, planes y riesgos |

## Comandos

`make help` lista las tareas (`test`, `lint`, `format`, `migrate`…). En `frontend/`:
`npm test`, `npm run typecheck` y `npm run lint`.

## 🔧 Troubleshooting — Development Frontend

### Frontend changes not visible after edit

1. **Hard refresh**: `Ctrl+Shift+R` (bypasses browser cache)
2. **Incognito window**: Rules out browser cache
3. **Check dev server logs**: `docker logs cine-platform-v2-frontend-dev-1 -f` — should show "Ready in Xs" and recompilation messages
4. **CSS cache busting**: Dev server adds `?v=<timestamp>` to CSS URLs — verify new timestamp appears after edit

### File watching not working in Docker/WSL

If edits don't trigger recompilation:

```bash
# Verify polling env vars are set in container
docker exec cine-platform-v2-frontend-dev-1 env | grep -E 'CHOKIDAR|WATCHPACK'
# Should output: CHOKIDAR_USEPOLLING=1 and WATCHPACK_POLLING=1
```

If missing, recreate the dev container:

```bash
docker compose up -d --force-recreate frontend-dev
```

### `.next` cache corruption

If build errors persist after config changes:

```bash
docker compose rm -sf frontend-dev
docker compose up -d --build frontend-dev
```

### El buscador de Descargas/Optimización devuelve 0 resultados

**Causa más frecuente**: Prowlarr rechaza al backend por cabecera `Host`. El
backend lo llama por DNS de Docker (`http://torrent-prowlarr:9696`), y Prowlarr
solo acepta los hosts listados en `AllowedHosts` (`/config/config.xml`). Cuando
el host no coincide responde `400 Bad Request - Invalid Hostname`.

**Comprobación**:

```bash
docker logs cine-platform-v2-backend-1 --tail 50 | grep -i prowlarr
# "The host 'torrent-prowlarr:9696' does not match an allowed host"
curl -s http://localhost:5003/api/v1/search/health
# {"catalog":true,"prowlarr":false,...}  -> Prowlarr no está disponible
```

**Solución**: permitir el host del backend en Prowlarr (o `*`).

```bash
docker stop torrent-prowlarr
docker run --rm -v cine_prowlarr_config_prod:/config alpine \
  sed -i 's|<AllowedHosts>[^<]*</AllowedHosts>|<AllowedHosts>*</AllowedHosts>|' /config/config.xml
docker start torrent-prowlarr
```

Tras el arreglo, `GET /api/v1/search/health` debe devolver `"prowlarr":true`.
Si ningún indexador responde, `POST /api/v1/search/torrents` devuelve **503**
con el detalle, en lugar de una lista vacía que parezca "sin resultados".

---

## 🚀 Quick Start (Development)

```bash
# 1. Start all services with the dev profile (fixed by COMPOSE_PROFILES=dev)
docker compose up -d --build

# 2. View frontend logs (shows HMR activity)
docker logs cine-platform-v2-frontend-dev-1 -f

# 3. Access at http://localhost:3003 (or your Tailscale IP:3003)
```