# ARCHITECTURE.md

# Cine Platform V2 - Arquitectura Oficial

## Propósito

Este documento define las decisiones arquitectónicas oficiales del proyecto.

Estas decisiones se consideran la línea base de la plataforma.

No deben modificarse sin una ADR (Architecture Decision Record) que justifique el cambio.

## Estado verificado del repositorio

Este documento describe la arquitectura objetivo. Las secciones marcadas como
**Estado real** describen lo que el código hace hoy, verificado contra el
repositorio. Cuando objetivo y realidad difieren, la diferencia queda explícita.

El estado detallado está en `docs/project-status/`:

- `ARCHITECTURE_STATE.md`
- `BACKEND_STATUS.md`
- `FRONTEND_STATUS.md`
- `SECURITY_STATUS.md`
- `TECHNICAL_DEBT.md`

---

# Objetivos del sistema

Cine Platform V2 debe ser:

- Totalmente desacoplada.
- Mantenible a largo plazo.
- Fácilmente testeable.
- Escalable.
- Observable.
- Segura.
- Preparada para futuras integraciones de IA.
- Preparada para clientes web, móvil y API pública.

---

# Principios arquitectónicos

## Arquitectura Hexagonal

La arquitectura oficial del proyecto es Hexagonal Architecture (Ports & Adapters).

Todo el sistema debe construirse alrededor del dominio.

Las dependencias apuntan siempre hacia el interior.

Flujo conceptual:

Infrastructure
→ Adapters
→ Application
→ Domain

Nunca al revés.

---

## Clean Architecture

Se aplicarán los principios de Clean Architecture.

Separación obligatoria entre:

- Domain
- Application
- Ports
- Adapters
- Infrastructure

---

## API First

La API es la fuente de verdad del sistema.

Toda funcionalidad debe existir primero como caso de uso y API.

La UI es un consumidor de la API.

---

## Domain First

Las decisiones de negocio tienen prioridad sobre las decisiones tecnológicas.

Primero se diseña:

- Dominio
- Entidades
- Casos de uso
- Reglas de negocio

Después:

- Base de datos
- API
- Frontend

---

# Arquitectura de alto nivel

```text
┌───────────────────────────┐
│       Next.js Frontend    │
└──────────────┬────────────┘
               │
               ▼
┌───────────────────────────┐
│        FastAPI API        │
└──────────────┬────────────┘
               │
               ▼
┌───────────────────────────┐
│        Application        │
└──────────────┬────────────┘
               │
               ▼
┌───────────────────────────┐
│          Domain           │
└──────────────┬────────────┘
               │ puertos
               ▼
┌───────────────────────────┐
│      Adapters/outgoing    │
└───────┬───────────┬───────┘
        ▼           ▼
   PostgreSQL     Redis
                  (caché de catálogo)
```

El dominio no accede a PostgreSQL ni a Redis. Solo conoce puertos. El acceso
real lo hacen los adaptadores de salida.

---

# Backend

## Stack oficial

- Python 3.12+
- FastAPI
- SQLAlchemy 2.x
- Alembic
- PostgreSQL
- Redis
- Pydantic

### Estado real

- FastAPI, SQLAlchemy 2.x, Alembic, PostgreSQL y Pydantic están en uso.
- Redis se usa como caché del catálogo
  (`src/catalog/adapters/outgoing/redis_catalog_cache_adapter.py`).
- No existe `backend/`. El código está en la raíz del repositorio.

---

## Estructura real

```text
server.py
src/
├── administration/
├── bootstrap/    # composición: contenedor, dependencias, sesión, Unit of Work
├── catalog/
├── comments/
├── download/
├── optimizer/
├── player/
├── search/
├── shared/       # kernel, configuración y adaptadores comunes
├── user/
└── watchlist/

infrastructure/database/   # migraciones Alembic
```

Cada contexto se divide en `domain/`, `application/` y `adapters/`
(`incoming`, `outgoing`, `persistence`) según lo que necesite. Los límites entre
capas y contextos los verifica `tests/architecture/test_boundaries.py`
(ver `ADR-024` y `ADR-025`).

---

## Domain

Contiene:

- Entidades
- Value Objects
- Reglas de negocio
- Contratos del dominio

Prohibido:

- SQLAlchemy
- FastAPI
- Redis
- PostgreSQL
- Requests
- HTTP
- Frameworks externos

---

## Application

Responsable de:

- Casos de uso
- DTOs
- Orquestación

No contiene:

- Persistencia
- HTTP
- Frameworks

---

## Ports

Define contratos para:

- Repositorios
- Servicios externos
- Mensajería
- Cache

---

## Adapters

Implementan los contratos definidos por los puertos.

Ejemplos:

- PostgreSQL Repository
- Redis Cache
- TMDB Client
- OAuth Provider

---

## Infrastructure

Contiene:

- Configuración
- Logging
- Dependencias
- Bootstrap
- Wiring

---

# Frontend

## Stack oficial

- Next.js
- React
- TypeScript
- Tailwind
- TanStack Query
- Zustand

### Estado real

- En uso: Next.js 14, React 18, TypeScript, Zustand, TanStack Query.
- Tailwind **no está instalado ni configurado**. La decisión de
  `ADR-012-tema-visual-tailwind.md` no refleja el estado actual.

---

## Filosofía

El frontend es un cliente externo.

Nunca debe contener:

- Reglas de negocio principales.
- Acceso directo a bases de datos.
- Lógica de persistencia.

Toda funcionalidad proviene de la API.

---

## Organización

```text
frontend/

src/

├── app/
├── components/
├── hooks/
├── lib/
├── stores/
└── tests/
```

### Estado real

- Existen `app/`, `components/`, `hooks/`, `lib/`, `stores/`, `types/` y
  `tests/`. No existen `features/` ni `services/`.
- Los tipos de la API se generan desde `openapi.json` (`npm run types:api`).

---

# Persistencia

## Base principal

PostgreSQL.

Persistencia transaccional oficial.

### Estado real

- El motor y las sesiones se crean en `src/bootstrap/session.py`.
- Un Unit of Work comparte una sesión por petición entre repositorios
  (`src/bootstrap/unit_of_work.py`, `ADR-014`).
- El esquema se versiona con Alembic en `infrastructure/database/`.

---

## Caché

Redis.

Usos permitidos:

- Caché
- Sesiones
- Rate Limiting
- Colas ligeras
- Datos temporales

Redis nunca será la fuente principal de verdad.

### Estado real

- Solo se usa como caché del catálogo. No hay sesiones, rate limiting ni colas
  sobre Redis.

---

# Comunicación

## Cliente → Servidor

REST API.

Formato estándar:

```json
{
  "data": {},
  "meta": {},
  "errors": []
}
```

---

## Tiempo real

WebSockets únicamente cuando exista necesidad real.

Ejemplos:

- Chat
- Notificaciones
- Descargas
- Estado de reproducción

---

# Testing

## Filosofía

TDD obligatorio.

---

## Backend

Herramienta oficial:

- Pytest

Tipos:

- Unit Tests
- Integration Tests

---

## Frontend

Herramientas oficiales:

- Vitest
- Testing Library
- Playwright

Tipos:

- Unit Tests
- Component Tests
- End-to-End Tests

---

# Entornos

## DEV

Objetivo:

Máxima velocidad de desarrollo.

Características:

- Hot reload.
- Sin Docker obligatorio.
- Debugging sencillo.
- Ciclos de feedback rápidos.

Backend:

```bash
uvicorn
pytest
```

Frontend:

```bash
npm run dev
```

---

## PROD

Objetivo:

Despliegue seguro y reproducible.

Características:

- Docker obligatorio.
- Images inmutables.
- Variables de entorno.
- Logging estructurado.
- Observabilidad.
- Health Checks.

Comando esperado:

```bash
docker compose up -d
```

### Estado real

- `docker compose config` es válido.
- El despliegue completo de PROD está pendiente de validar.
- El repositorio no tiene `git remote`: el CI no se ha ejecutado.

---

# Docker

Docker es obligatorio para producción.

Docker no es obligatorio para desarrollo local.

La experiencia del desarrollador tiene prioridad en entorno DEV.

---

# Observabilidad

El sistema debe exponer:

- Health Check
- Métricas
- Logs estructurados

Preparado para:

- Prometheus
- Grafana
- Loki

## Estado real

- `/health` comprueba la base de datos y responde 503 si no está accesible.
- `/metrics` exige el token `METRICS_TOKEN`; sin él responde 404.
- Middleware de observabilidad con `X-Request-ID`, `X-Correlation-ID`, logs JSON
  y duración por petición.
- No existen `/ready`, trazas distribuidas, alertas, dashboards ni recolección
  centralizada de logs.

---

# Seguridad

Requisitos mínimos:

- JWT
- Refresh Tokens
- Secrets mediante variables de entorno
- HTTPS en producción
- Validación de entrada
- Sanitización de datos

La autenticación, la sesión y la autorización se describen en la sección
siguiente y en `ADR-013`, `ADR-015`, `ADR-016`, `ADR-017`, `ADR-018` y
`ADR-021`. Los endpoints de administración exigen `require_admin`.

---

# Sesión de navegador (Fase 8 y 9 de Sprint A)

## Cookies de sesión

| Cookie | Valor | HttpOnly | Secure | SameSite | Path |
|--------|-------|----------|--------|----------|------|
| `cine_access_token` | JWT interno HS256 | sí | `COOKIE_SECURE` (default `true`) | `Lax` | `/` |
| `cine_refresh_token` | Refresh opaco (256 bits, hasheado en PostgreSQL) | sí | `COOKIE_SECURE` | `Lax` | `/api/v1/users/auth` |
| `cine_csrf_token` | Token double-submit (legible por JS) | no | `COOKIE_SECURE` | `Lax` | `/` |

- El access viaja en todas las peticiones (`Path=/`).
- El refresh solo se envía a `/api/v1/users/auth` (restricción de `Path`).
- El frontend nunca lee, escribe ni envía el token manualmente.

## Flujo de autenticación

```text
Frontend
  → servidor OAuth2 externo (PKCE)
  → callback con code
  → POST /users/auth/token
  → FastAPI valida el code contra OAuth2
  → FastAPI obtiene el perfil
  → FastAPI vincula o crea el usuario local
  → FastAPI firma un JWT interno (HS256, 15 min)
  → FastAPI fija cookies httpOnly (access, refresh, CSRF)
  → cada petición envía cookie cine_access_token
  → get_current_user resuelve la identidad (cookie > Bearer, nunca cae al Bearer)
```

Decisión registrada en `ADR-013-internal-jwt.md`, `ADR-015-http-only-session-cookie.md` y `ADR-016-user-identity-from-session.md`.

## Refresh y rotación (Fase 8)

- `POST /auth/refresh` lee la cookie `cine_refresh_token`, valida el hash, revoca el usado y emite uno nuevo en la misma `family_id`, junto con un nuevo JWT de access.
- Detección de reutilización: si se reutiliza un refresh ya revocado, se revoca toda la familia y se responde 401.
- TTL: access 15 minutos (`ACCESS_TOKEN_TTL_MINUTES`), refresh 7 días (`REFRESH_TOKEN_TTL_DAYS`).
- El refresh no es deslizante: solo se renueva en `/auth/refresh`.

## Logout (Fase 8)

- `POST /auth/logout` borra las tres cookies (`cine_access_token`, `cine_refresh_token`, `cine_csrf_token`) con expiración pasada, manteniendo `HttpOnly`, `Secure`, `SameSite`, `Path` y `Domain`.
- Revoca el refresh token en PostgreSQL.
- Exige CSRF si hay cookie de sesión válida.
- Ventana de exposición tras logout: el access token sigue siendo válido en el servidor hasta que expire, como máximo 15 minutos. No existe lista de denegación de access tokens.

## CORS

- `allow_credentials=True`.
- `allow_origins` se lee de `CORS_ALLOWED_ORIGINS`, lista explícita.
- Prohibido `*` con credenciales; el arranque falla si la lista está vacía o contiene `*`.
- `allow_methods`: `GET, POST, PUT, PATCH, DELETE, OPTIONS`.
- `allow_headers`: `Authorization`, `Content-Type`, `X-CSRF-Token`, `X-Request-ID`.

## CSRF (double-submit cookie, Fase 6)

- Se exige si y solo si la petición viene autenticada por cookie `cine_access_token` válida.
- Cookie válida + Bearer válido juntos: NO se salta CSRF.
- Comparación en tiempo constante (`hmac.compare_digest`).
- Sin CSRF válido, la petición mutante con cookie se rechaza con 403.

---

# IA y búsqueda semántica

No forman parte del MVP.

La arquitectura debe permitir su incorporación futura.

Posibles componentes futuros:

- MCP
- Ollama
- OpenAI Compatible APIs
- Qdrant
- LanceDB
- Embeddings

Estas capacidades deberán implementarse como adaptadores externos.

Nunca dentro del dominio.

---

# Integraciones externas

Todas las integraciones deben implementarse mediante puertos y adaptadores.

Ejemplos:

- OAuth2
- TMDB
- Prowlarr
- Jackett
- Transmission
- FFmpeg
- Servicios de IA

Nunca deben consumirse directamente desde los casos de uso.

---

# ADR

Toda modificación de este documento requiere una ADR.

Ubicación:

```text
docs/adr/
```

La carpeta real es `docs/adr/`, no `docs/adr/`.

La numeración es única y correlativa; el listado es el contenido de la carpeta.

---

# Regla final

Si existe conflicto entre:

- rapidez y arquitectura

prevalece arquitectura.

Si existe conflicto entre:

- comodidad temporal y mantenibilidad

prevalece mantenibilidad.

Las decisiones deben optimizar los próximos cinco años del proyecto, no la próxima semana.
