"""FastAPI application entrypoint - Cine Platform V2"""

import hmac
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import Response
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from src.bootstrap.api_router import router as api_v1_router
from src.bootstrap.container import torrent_optimizer_service
from src.bootstrap.exception_handlers import register_domain_exception_handlers
from src.bootstrap.session import new_session
from src.shared import config
from src.shared.adapters.observability_middleware import ObservabilityMiddleware
from src.shared.config import (
    APP_ENV,
    CORS_ALLOWED_HEADERS,
    CORS_ALLOWED_METHODS,
    CORS_ALLOWED_ORIGINS,
    DEBUG,
    validate_addresses,
    validate_cors_config,
    validate_secrets,
)
from src.shared.observability.metrics import (
    CONTENT_TYPE_LATEST,
    generate_latest,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Los monitores de optimización viven en memoria: reconectarlos al arrancar.
    try:
        torrent_optimizer_service().recover_interrupted()
    except Exception:
        logger.exception("No se pudieron recuperar las optimizaciones interrumpidas")
    yield


# Initialize FastAPI
app = FastAPI(
    lifespan=lifespan,
    title="Cine Platform V2",
    description="Modern multimedia catalog and streaming platform - Hexagonal Architecture",
    version="2.0.0",
    debug=DEBUG,
)

# OpenAPI / Swagger documentation is available at /docs, /redoc and /openapi.json
# (enabled by default in FastAPI)


# Swagger conoce la autenticación HTTPBearer (Fase 2 de Sprint A).
# Declara el esquema BearerAuth para que el botón "Authorize" aparezca en /docs.
# No protege rutas todavía; solo declara el esquema de seguridad global.
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema
    openapi_schema = get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes,
    )
    openapi_schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }
    openapi_schema["security"] = [{"BearerAuth": []}]
    app.openapi_schema = openapi_schema
    return app.openapi_schema


app.openapi = custom_openapi  # type: ignore[method-assign]

# Validar configuracion de CORS antes de montar el middleware.
# Fallo temprano en arranque si CORS_ALLOWED_ORIGINS esta vacio o contiene '*'.
validate_cors_config()

# Fuera de desarrollo explicito no se arranca sin secretos propios.
validate_secrets()
validate_addresses()

# CORS middleware: origenes explicitos, credenciales, metodos y cabeceras cerradas.
# Prohibido '*' con allow_credentials=True (validado arriba).
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=CORS_ALLOWED_METHODS,
    allow_headers=CORS_ALLOWED_HEADERS,
    expose_headers=[],
    max_age=600,
)

# Observability middleware: request/correlation ID, structured logs, Prometheus metrics.
app.add_middleware(ObservabilityMiddleware)

# Domain exception handlers (HTTP boundary mapping)
register_domain_exception_handlers(app)

# REST API routes (hexagonal incoming adapter layer)
app.include_router(api_v1_router)


@app.get("/")
async def root():
    return {"message": "Cine Platform V2 - Hexagonal Architecture"}


@app.get("/health")
def health_check(response: Response):
    """Sano solo si la base de datos responde."""
    session = None
    try:
        session = new_session()
        session.execute(text("SELECT 1"))
    except SQLAlchemyError:
        logger.exception("Healthcheck: base de datos inaccesible")
        response.status_code = 503
        return {"status": "unhealthy", "env": APP_ENV}
    finally:
        if session is not None:
            session.close()
    return {"status": "healthy", "env": APP_ENV}


@app.get("/metrics", include_in_schema=False)
def metrics(authorization: str = Header("")):
    """Endpoint de métricas Prometheus para scraping.

    Solo existe para quien presente el token de METRICS_TOKEN.
    """
    expected = f"Bearer {config.METRICS_TOKEN}"
    if not config.METRICS_TOKEN or not hmac.compare_digest(
        authorization.encode(), expected.encode()
    ):
        raise HTTPException(status_code=404)
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


if __name__ == "__main__":
    import os

    import uvicorn

    uvicorn.run(app, host=os.environ["SERVER_HOST"], port=5000)
