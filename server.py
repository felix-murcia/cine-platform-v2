"""FastAPI application entrypoint - Cine Platform V2"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.responses import Response

from src.shared.config import APP_ENV, DEBUG
from src.shared.observability.middleware import ObservabilityMiddleware
from src.shared.observability.metrics import (
    generate_latest,
    CONTENT_TYPE_LATEST,
)

from adapters.incoming.api.v1 import router as api_v1_router

# Initialize FastAPI
app = FastAPI(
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


app.openapi = custom_openapi

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Observability middleware: request/correlation ID, structured logs, Prometheus metrics.
app.add_middleware(ObservabilityMiddleware)

# REST API routes (hexagonal incoming adapter layer)
app.include_router(api_v1_router)


@app.get("/")
async def root():
    return {"message": "Cine Platform V2 - Hexagonal Architecture"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "env": APP_ENV}


@app.get("/metrics", include_in_schema=False)
def metrics():
    """Endpoint de métricas Prometheus para scraping."""
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=5000)
