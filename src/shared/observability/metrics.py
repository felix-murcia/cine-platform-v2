"""Metricas Prometheus para la capa de observabilidad.

Todas las metricas viven fuera del dominio y de la aplicacion.
"""

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)

# Total de peticiones HTTP por metodo, endpoint y codigo de estado.
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total number of HTTP requests",
    ["method", "endpoint", "status_code"],
)

# Duracion de peticiones HTTP en segundos por metodo y endpoint.
HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)

# Total de peticiones con error por metodo, endpoint y codigo de estado.
HTTP_REQUESTS_ERRORS_TOTAL = Counter(
    "http_requests_errors_total",
    "Total number of HTTP requests that resulted in an error",
    ["method", "endpoint", "status_code"],
)

# Peticiones en curso por metodo y endpoint.
HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being processed",
    ["method", "endpoint"],
)

__all__ = [
    "CONTENT_TYPE_LATEST",
    "HTTP_REQUESTS_ERRORS_TOTAL",
    "HTTP_REQUESTS_IN_PROGRESS",
    "HTTP_REQUESTS_TOTAL",
    "HTTP_REQUEST_DURATION_SECONDS",
    "generate_latest",
]
