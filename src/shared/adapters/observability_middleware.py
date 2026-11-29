"""Middleware de observabilidad para FastAPI.

Inyecta/conserva X-Request-ID y X-Correlation-ID, mide la duracion de cada
peticion, emite un log JSON estructurado y registra metricas Prometheus.
Todo fuera del dominio y de la aplicacion.
"""

import time
import traceback
import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from src.shared.observability.logger import (
    error,
    info,
    set_correlation_id,
    set_request_id,
)
from src.shared.observability.metrics import (
    HTTP_REQUEST_DURATION_SECONDS,
    HTTP_REQUESTS_ERRORS_TOTAL,
    HTTP_REQUESTS_IN_PROGRESS,
    HTTP_REQUESTS_TOTAL,
)

REQUEST_ID_HEADER = "x-request-id"
CORRELATION_ID_HEADER = "x-correlation-id"


def _bind_request_ids(request: Request) -> str:
    """Fija Request-ID y Correlation-ID en el contexto; devuelve el primero."""
    request_id = request.headers.get(REQUEST_ID_HEADER) or str(uuid.uuid4())
    set_request_id(request_id)
    set_correlation_id(request.headers.get(CORRELATION_ID_HEADER) or request_id)
    return request_id


def _record_metrics(
    method: str, endpoint: str, status_code: int, duration: float
) -> None:
    labels = {"method": method, "endpoint": endpoint}
    HTTP_REQUESTS_TOTAL.labels(**labels, status_code=str(status_code)).inc()
    HTTP_REQUEST_DURATION_SECONDS.labels(**labels).observe(duration)
    if status_code >= 400:
        HTTP_REQUESTS_ERRORS_TOTAL.labels(**labels, status_code=str(status_code)).inc()


def _internal_error_response(request_id: str) -> Response:
    response = Response(
        content='{"detail":"internal server error"}',
        status_code=500,
        media_type="application/json",
    )
    response.headers[REQUEST_ID_HEADER] = request_id
    return response


def _log_request(
    request: Request, request_id: str, status_code: int, duration: float
) -> None:
    info(
        "http.request",
        request_id=request_id,
        method=request.method,
        path=request.url.path,
        status_code=status_code,
        duration_ms=round(duration * 1000, 2),
        client_ip=request.client.host if request.client else "unknown",
        user_agent=request.headers.get("user-agent", ""),
    )


class ObservabilityMiddleware(BaseHTTPMiddleware):
    """Middleware ASGI que ańade observabilidad a cada peticion HTTP."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = _bind_request_ids(request)

        method = request.method
        endpoint = request.url.path

        # --- Gauge: peticiones en curso ---
        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).inc()

        start_time = time.perf_counter()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code

            duration = time.perf_counter() - start_time
            _record_metrics(method, endpoint, status_code, duration)

            # --- Header de respuesta ---
            response.headers[REQUEST_ID_HEADER] = request_id

            _log_request(request, request_id, status_code, duration)

            return response

        except Exception as exc:  # noqa: BLE001 - ya registra stack_trace
            duration = time.perf_counter() - start_time

            _record_metrics(method, endpoint, 500, duration)

            # --- Log estructurado de error ---
            error(
                "http.request.error",
                request_id=request_id,
                path=endpoint,
                error_type=type(exc).__name__,
                error_message=str(exc),
                stack_trace=traceback.format_exc(),
            )

            return _internal_error_response(request_id)

        finally:
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, endpoint=endpoint).dec()
