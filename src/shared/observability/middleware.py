"""Middleware de observabilidad para FastAPI.

Inyecta/conserva X-Request-ID y X-Correlation-ID, mide la duracion de cada
peticion, emite un log JSON estructurado y registra metricas Prometheus.
Todo fuera del dominio y de la aplicacion.
"""
import time
import uuid
import traceback
from typing import Callable, Awaitable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.shared.observability.logger import (
    set_request_id,
    set_correlation_id,
    get_request_id,
    info,
    error,
)
from src.shared.observability.metrics import (
    HTTP_REQUESTS_TOTAL,
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_ERRORS_TOTAL,
    HTTP_REQUESTS_IN_PROGRESS,
)

REQUEST_ID_HEADER = "x-request-id"
CORRELATION_ID_HEADER = "x-correlation-id"


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Middleware ASGI que ańade observabilidad a cada peticion HTTP."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # --- Request / Correlation ID ---
        client_request_id = request.headers.get(REQUEST_ID_HEADER)
        request_id = client_request_id or str(uuid.uuid4())

        client_correlation_id = request.headers.get(CORRELATION_ID_HEADER)
        correlation_id = client_correlation_id or request_id

        set_request_id(request_id)
        set_correlation_id(correlation_id)

        method = request.method
        endpoint = request.url.path
        client_ip = request.client.host if request.client else "unknown"
        user_agent = request.headers.get("user-agent", "")

        # --- Gauge: peticiones en curso ---
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()

        start_time = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code

            # --- Metricas de exito ---
            HTTP_REQUESTS_TOTAL.labels(
                method=method, endpoint=endpoint, status_code=str(status_code)
            ).inc()
            duration = time.perf_counter() - start_time
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method, endpoint=endpoint
            ).observe(duration)

            if status_code >= 400:
                HTTP_REQUESTS_ERRORS_TOTAL.labels(
                    method=method, endpoint=endpoint, status_code=str(status_code)
                ).inc()

            # --- Header de respuesta ---
            response.headers[REQUEST_ID_HEADER] = request_id

            # --- Log estructurado de peticion ---
            info(
                "http.request",
                request_id=request_id,
                method=method,
                path=endpoint,
                status_code=status_code,
                duration_ms=round(duration * 1000, 2),
                client_ip=client_ip,
                user_agent=user_agent,
            )

            return response

        except Exception as exc:  # noqa: BLE001 - se registra y se devuelve 500
            duration = time.perf_counter() - start_time

            # --- Metricas de error ---
            HTTP_REQUESTS_TOTAL.labels(
                method=method, endpoint=endpoint, status_code="500"
            ).inc()
            HTTP_REQUESTS_ERRORS_TOTAL.labels(
                method=method, endpoint=endpoint, status_code="500"
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method, endpoint=endpoint
            ).observe(duration)

            # --- Log estructurado de error ---
            error(
                "http.request.error",
                request_id=request_id,
                path=endpoint,
                error_type=type(exc).__name__,
                error_message=str(exc),
                stack_trace=traceback.format_exc(),
            )

            response = Response(
                content='{"detail":"internal server error"}',
                status_code=500,
                media_type="application/json",
            )
            response.headers[REQUEST_ID_HEADER] = request_id
            return response

        finally:
            HTTP_REQUESTS_IN_PROGRESS.labels(
                method=method, endpoint=endpoint
            ).dec()
