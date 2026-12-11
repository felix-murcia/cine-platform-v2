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

Plataforma multimedia con arquitectura hexagonal. Licencia MIT (`LICENSE`).

- Backend: FastAPI, SQLAlchemy, Alembic, PostgreSQL y Redis (`server.py`, `src/`).
- Frontend: Next.js, React y TypeScript (`frontend/`).
- Arquitectura: `docs/ARCHITECTURE.md`.

## Arranque con Docker

Requisitos: Docker y Docker Compose. Copia la plantilla de variables y rellena
los valores:

| Entorno | Plantilla | Fichero | Comando |
|---------|-----------|---------|---------|
| Desarrollo | `.env.dev.example` | `.env.dev` | `./run_dev.sh` |
| Producción | `.env.example` | `.env.prod` | `./run_prod.sh` |

La aplicación queda en `http://localhost:3003`. Desarrollo y producción usan el
mismo proyecto, puerto y volumen de PostgreSQL: arrancar uno sustituye al otro.
**Nunca `docker compose down -v`.**

Producción necesita secretos propios en `.env.prod` (`SECRET_KEY`,
`JWT_SECRET_KEY`, `STREAM_SIGNING_KEY`, `OAUTH2_CLIENT_SECRET`) y
`CORS_ALLOWED_ORIGINS`.

## Pruebas

`pytest` en la raíz y `npm test` en `frontend/`. `make help` lista el resto de
tareas (`lint`, `format`, `migrate`…).
