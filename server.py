"""FastAPI application entrypoint - Cine Platform V2"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.shared.config import APP_ENV, DEBUG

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

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# REST API routes (hexagonal incoming adapter layer)
app.include_router(api_v1_router)


@app.get("/")
async def root():
    return {"message": "Cine Platform V2 - Hexagonal Architecture"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "env": APP_ENV}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
