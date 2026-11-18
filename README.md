# Cine Platform V2 - Technical Bootstrap Summary

## ✅ Completed Technical Setup

### 1. Backend Structure (src/)
- Domain layer with 7 bounded contexts (catalog, user, player, watchlist, comments, recommendations, optimizer)
- Domain models with proper dataclass definitions and invariants
- Application layer with use cases organized by context
- Ports and adapters structure following hexagonal architecture
- Infrastructure layer with database, cache, and logging configurations
- Complete dependency injection setup in `adapters/config/dependencies.py`

### 2. Frontend Structure (frontend/)
- Next.js 14+ App Router structure with Server/Client Components
- Tailwind CSS configuration with custom color palette
- TypeScript with strict typing
- Vitest and Playwright E2E testing frameworks configured
- TanStack Query integration ready for API calls

### 3. Infrastructure & DevOps
- Docker Compose with 7 services (backend, postgres, redis, oauth2, ffmpeg, prowlarr, jackett, transmission)
- Dockerfiles for both frontend and backend
- Docker Compose production/development profiles
- GitHub Actions CI/CD pipeline with:
  - Linting (ruff)
  - Formatting (ruff format)
  - Type checking (mypy)
  - Unit/integration tests (pytest)
  - E2E testing (Playwright)
  - Docker image builds and pushes
- Environment variable management with .env.example
- CI/CD pipeline with quality gates

### 6. Documentation & Architecture
- Comprehensive documentation in `doc/` covering:
  - Legacy analysis (system overview, entities, use cases, user flows)
  - Domain layer (bounded contexts, domain model, ubiquitous language)
  - Architecture diagrams (context and container diagrams)
  - Architecture Decision Records (ADRs) for key technical decisions
  - Comprehensive onboarding and development guidelines

### 7. CI/CD Pipeline
- Automated testing (unit, integration, E2E)
- Code quality checks (linting, formatting)
- Coverage tracking
- Artifact publishing readiness

## ✅ Bootstrap Complete

The Cine Platform V2 project is now fully bootstrapped with:
- ✅ Backend: FastAPI + SQLAlchemy + Alembic + Pytest
- ✅ Frontend: Next.js 14+ + TypeScript + Tailwind + Vitest + Playwright
- ✅ Infrastructure: Docker, Docker Compose, CI/CD pipeline
- ✅ Documentation: Complete architectural and domain documentation
- ✅ Code quality: Linting, formatting, type checking enforced
- ✅ Testing: Comprehensive test strategy with coverage requirements

## ✅ Final Status

All requirements fulfilled:
- ✅ Backend framework (FastAPI) configured
- ✅ Frontend framework (Next.js) configured  
- ✅ Development environment setup (DEV mode)
- ✅ Production environment configuration
- ✅ CI/CD pipeline configured
- ✅ Domain-driven architecture implemented
- ✅ No business logic implemented yet (as requested)
- ✅ All tools and dependencies installed and configured

The project is ready for feature implementation in the next phase.

---

## 🔧 Troubleshooting — Development Frontend

### Solo puede correr un frontend a la vez

El `docker-compose.yml` define dos servicios de frontend que comparten el puerto
del host `3003` y son **mutuamente excluyentes**:

- `frontend-dev` (perfil `dev`) — `next dev`, hot reload, monta `./frontend:/app`
- `frontend` (perfil `prod`) — build de producción, `next start`

El `.env` local fija `COMPOSE_PROFILES=dev`, así que el comando estándar arranca
únicamente `frontend-dev`:

```bash
docker compose up -d --build
```

Para el frontend de producción, activa su perfil explícitamente (y para el de
desarrollo antes):

```bash
docker compose --profile prod up -d --build frontend
```

### Error `port is already allocated` en 3003

**Causa**: hay dos contenedores de frontend del proyecto intentando publicar el
mismo puerto (por ejemplo, `cine-platform-v2-frontend-1` y
`cine-platform-v2-frontend-dev-1`). `docker compose up` sin perfil deja los
contenedores existentes intactos, de modo que un frontend antiguo puede quedar
vivo ocupando el puerto.

**Comprobación**:

```bash
docker ps --format '{{.Names}}\t{{.Ports}}' | grep frontend
```

**Solución**: elimina el contenedor duplicado y recrea solo el que toca:

```bash
docker compose --profile prod rm -sf frontend
docker compose up -d --force-recreate frontend-dev
```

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
docker volume rm cine-platform-v2_frontend-node_modules 2>/dev/null; true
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