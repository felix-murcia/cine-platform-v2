[![CI](https://github.com/felix-murcia/cine-platform-v2/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/felix-murcia/cine-platform-v2/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.12-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/fastapi-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/next.js-14-black?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![TypeScript](https://img.shields.io/badge/typescript-5-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![PostgreSQL](https://img.shields.io/badge/postgresql-16-blue?logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/redis-7-DC382D?logo=redis&logoColor=white)](https://redis.io/)
[![Docker](https://img.shields.io/badge/docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![OAuth2 / PKCE](https://img.shields.io/badge/auth-OAuth2%20%2B%20PKCE-orange?logo=openid&logoColor=white)]()
[![Architecture](https://img.shields.io/badge/architecture-hexagonal-blueviolet)](docs/ARCHITECTURE.md)
[![FFmpeg](https://img.shields.io/badge/ffmpeg-powered-007808?logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)

# Cine Platform V2

Plataforma multimedia autoalojada para gestionar y ver tu propia biblioteca de películas y series. Cataloga el contenido con metadatos de TMDB, lo reproduce en el navegador con URLs de streaming firmadas, guarda favoritos, historial y progreso por usuario, y permite descargar y optimizar vídeo desde un panel de administración. Backend FastAPI con arquitectura hexagonal y frontend Next.js.

**Público objetivo:** quien quiere montar su propia videoteca en casa con inicio de sesión centralizado, y quien busca un ejemplo de FastAPI y Next.js con arquitectura hexagonal y TDD.

![Catálogo de películas](docs/images/catalog.webp)

---

## Funcionalidades

- **Catálogo de películas y series** con ficha de detalle (sinopsis, reparto, géneros, tráiler). Las series se organizan por temporadas y capítulos, con un selector de temporada.
- **Reproducción en el navegador** con URLs de streaming firmadas (`STREAM_SIGNING_KEY`) y subtítulos.
- **Enviar a TV** (cast) desde el reproductor.
- **Favoritos, historial y reanudación** del vídeo donde lo dejaste, por usuario.
- **Comentarios** en las fichas y **propuestas** de contenido nuevo por parte de los usuarios.
- **Búsqueda** en el catálogo y de torrents mediante Prowlarr.
- **Descargas** con Transmission y **optimización** de vídeo mediante una API de FFmpeg, con cola e historial.
- **Panel de administración:** gestión del catálogo, sincronización con TMDB, optimización y descargas.
- **Autenticación OAuth2 con PKCE** contra [OAuth2Server](https://github.com/felix-murcia/OAuth2Server), el servidor de autenticación que utiliza la aplicación para el inicio de sesión.
- **Pósters servidos desde la base de datos**, nunca desde URLs externas.
- **Diseño adaptado a móvil** y tema oscuro.

---

## Capturas

| Panel de administración | Descargas y optimización |
|---|---|
| ![Panel de administración](docs/images/panel-admin.webp) | ![Descargas y optimización](docs/images/descargas-optimizacion.webp) |

---

## Arquitectura

Backend **hexagonal** (puertos y adaptadores) organizado por contexto de negocio. Las dependencias apuntan siempre hacia el dominio.

```
Frontend (Next.js) ──► API (FastAPI) ──► application (casos de uso) ──► domain
                                                  ▲
                          adapters / infrastructure ┘   (PostgreSQL, Redis, FFmpeg API, Transmission, Prowlarr, TMDB)
```

Cada contexto (`src/<contexto>/`) separa `domain/`, `application/` y `adapters/`. La composición de dependencias está en `src/bootstrap/`. El detalle de las decisiones está en `docs/ARCHITECTURE.md`.

### Contextos

| Contexto | Responsabilidad |
|---|---|
| `catalog` | Películas, series, metadatos y pósters |
| `user` | Usuarios, sesión y autenticación |
| `player` | Streaming firmado, subtítulos y cast |
| `watchlist` | Favoritos, historial y progreso |
| `comments`, `proposals` | Comentarios y propuestas de contenido |
| `search` | Búsqueda en catálogo y torrents |
| `download`, `optimizer` | Descargas y optimización de vídeo |
| `administration` | Operaciones del panel de administración |

### Autenticación

La aplicación no gestiona contraseñas: delega el inicio de sesión en [OAuth2Server](https://github.com/felix-murcia/OAuth2Server) (flujo de código con PKCE). Tras el login, el backend emite su propio JWT y lo guarda en una cookie de sesión. Hay que tener OAuth2Server en marcha y registrar esta aplicación como cliente.

---

## Stack

| Capa | Tecnología |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2.0, Alembic |
| Base de datos y caché | PostgreSQL 16, Redis 7 |
| Frontend | Next.js 14, React 18, TypeScript, TanStack Query, Zustand |
| Autenticación | OAuth2 + PKCE ([OAuth2Server](https://github.com/felix-murcia/OAuth2Server)) |
| Vídeo | API de FFmpeg externa, Transmission, Prowlarr |
| Pruebas | Pytest, Vitest, Testing Library, Playwright |
| Calidad | Ruff, mypy |
| Contenedores | Docker Compose (desarrollo y producción) |
| CI | GitHub Actions: lint, tipos, pruebas de backend y frontend, E2E |

---

## Requisitos

- Docker y Docker Compose v2.
- [OAuth2Server](https://github.com/felix-murcia/OAuth2Server) en marcha: es el que utiliza la aplicación para el inicio de sesión.
- Una API de FFmpeg, Transmission y Prowlarr si se quieren usar las descargas y la optimización.
- Una clave de [TMDB](https://www.themoviedb.org/) para sincronizar metadatos.
- Para desarrollo sin Docker: Python 3.12 y Node.js 22.

---

## Puesta en marcha

### 1. Configuración

```bash
cp .env.dev.example .env.dev    # desarrollo
cp .env.example .env.prod       # producción
```

Rellena los valores. Los ficheros `.env*` no se suben al repositorio.

### 2. Desarrollo

```bash
./run_dev.sh
```

Levanta el stack de desarrollo con recarga automática. La aplicación queda en `http://localhost:3003`. `./run_front_dev.sh` reconstruye solo el frontend con desarrollo ya levantado.

### 3. Producción

```bash
./run_prod.sh
```

Usa `docker-compose.prod.yml` y `.env.prod`. Crea o actualiza el rol `cine_prod` de PostgreSQL con la contraseña de `DATABASE_URL`. El backend escucha en el puerto `5003` y el frontend en el `3003`.

Desarrollo y producción comparten proyecto, puerto y volumen de PostgreSQL: arrancar uno sustituye al otro. **Nunca `docker compose down -v`**: borraría la base de datos.

### 4. Sin Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
alembic upgrade head
uvicorn server:app --reload --port 5000

# Frontend (otra terminal)
cd frontend && npm install && npm run dev
```

Necesitas PostgreSQL y Redis accesibles según `DATABASE_URL` y `REDIS_URL`.

---

## Configuración

Todas las direcciones y secretos salen de variables de entorno; no hay valores por defecto con direcciones reales. Las plantillas con todas las variables son `.env.dev.example` y `.env.example`.

| Variable | Uso |
|---|---|
| `DATABASE_URL`, `REDIS_URL` | PostgreSQL y Redis |
| `SECRET_KEY`, `JWT_SECRET_KEY`, `STREAM_SIGNING_KEY` | Secretos de sesión, JWT y firma del streaming |
| `OAUTH2_URL`, `PUBLIC_OAUTH2_URL`, `OAUTH2_CLIENT_ID`, `OAUTH2_CLIENT_SECRET` | Conexión con OAuth2Server |
| `OAUTH2_REDIRECT_URI` | URL de retorno tras el login |
| `CORS_ALLOWED_ORIGINS` | Orígenes permitidos (obligatorio en producción) |
| `FFMPEG_API_URL`, `FFMPEG_API_KEY` | API de FFmpeg para optimizar vídeo |
| `PROWLARR_URL`, `PROWLARR_API_KEY` | Búsqueda de torrents |
| `TRANSMISSION_URL`, `TRANSMISSION_USERNAME`, `TRANSMISSION_PASSWORD` | Descargas |
| `MOVIES_FOLDER`, `SERIES_FOLDER` | Carpetas de la biblioteca |
| `TMDB_API_URL`, `TMDB_IMAGE_URL`, `TRAILER_WATCH_URL` | Metadatos, pósters y tráilers |

---

## API

La API vive bajo `/api/v1`, con documentación interactiva de FastAPI en `/docs` y el esquema en `openapi.json` (el CI comprueba que está actualizado).

| Prefijo | Contenido |
|---|---|
| `/catalog` | Películas, series y metadatos |
| `/users` | Sesión, perfil y callback de OAuth2 |
| `/player` | Streaming y subtítulos |
| `/cast` | Enviar a TV |
| `/watchlist` | Favoritos, historial y progreso |
| `/comments` | Comentarios |
| `/search` | Búsqueda de catálogo y torrents |
| `/downloads` | Descargas |
| `/optimizer`, `/optimization-history` | Optimización de vídeo |

---

## Estructura

```
src/                  Backend por contextos (domain, application, adapters)
  bootstrap/          Composición de dependencias y router de la API
  shared/             Configuración, persistencia y observabilidad comunes
frontend/             Next.js (app/, components/, lib/, stores/, e2e/)
infrastructure/       Migraciones de Alembic
scripts/              Entrypoint de Docker, sincronización y utilidades de E2E
tests/                unit, integration, architecture, characterization, e2e
docs/ARCHITECTURE.md  Decisiones de arquitectura
```

---

## Tests

```bash
pytest                          # backend
cd frontend && npm test         # frontend (Vitest)
cd frontend && npm run test:e2e # E2E (Playwright)
make help                       # resto de tareas (lint, format, migrate…)
```

El CI ejecuta Ruff, mypy, las pruebas de backend con PostgreSQL y Redis, el lint, el typecheck y las pruebas del frontend, y las pruebas E2E.

---

## Cómo contribuir

1. Crea una rama desde `master` por cambio.
2. Escribe primero la prueba (TDD) y comprueba que falla.
3. Mantén el dominio sin dependencias de frameworks y respeta los límites de cada contexto.
4. Haz commits atómicos y abre un pull request con el CI en verde.

---

## Licencia

MIT. Consulta [`LICENSE`](LICENSE).
