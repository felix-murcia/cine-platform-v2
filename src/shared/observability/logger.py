"""Logger estructurado JSON con request/correlation ID por peticion.

Usa contextvars para propagar request_id y correlation_id a traves de
la pila de llamadas sin pasarlos como argumento en cada funcion.
Fuera del dominio y de la aplicacion.
"""
import json
import logging
import sys
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class _StdoutHandler(logging.StreamHandler):
    """Handler que escribe a sys.stdout resuelto en cada emit (compatible con pytest capsys)."""

    def emit(self, record: logging.LogRecord) -> None:
        self.stream = sys.stdout
        super().emit(record)

_request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)
_correlation_id_var: ContextVar[Optional[str]] = ContextVar(
    "correlation_id", default=None
)


def set_request_id(value: Optional[str]) -> None:
    """Establece el request_id para la ejecucion actual (task/asyncio)."""
    _request_id_var.set(value)


def set_correlation_id(value: Optional[str]) -> None:
    """Establece el correlation_id para la ejecucion actual."""
    _correlation_id_var.set(value)


def get_request_id() -> Optional[str]:
    return _request_id_var.get()


def get_correlation_id() -> Optional[str]:
    return _correlation_id_var.get()


class StructuredLogger:
    """Logger que emite una linea JSON por registro."""

    def __init__(self, name: str = "cine-platform-v2"):
        self._logger = logging.getLogger(name)
        handler = _StdoutHandler()
        handler.setFormatter(logging.Formatter("%(message)s"))
        # Evita duplicar handlers si se reinstancia.
        if not self._logger.handlers:
            self._logger.addHandler(handler)
        self._logger.setLevel(logging.INFO)
        self._logger.propagate = False

    def _build(self, level: str, message: str, **kwargs: Any) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": level,
            "message": message,
            "service": "cine-platform-v2",
            "request_id": get_request_id(),
            "correlation_id": get_correlation_id(),
        }
        log_data.update(kwargs)
        return json.dumps(log_data, default=str)

    def info(self, message: str, **kwargs: Any) -> None:
        self._logger.info(self._build("INFO", message, **kwargs))

    def error(self, message: str, **kwargs: Any) -> None:
        self._logger.error(self._build("ERROR", message, **kwargs))

    def warning(self, message: str, **kwargs: Any) -> None:
        self._logger.warning(self._build("WARNING", message, **kwargs))

    def debug(self, message: str, **kwargs: Any) -> None:
        self._logger.debug(self._build("DEBUG", message, **kwargs))


# Instancia por conveniencia para uso directo.
logger = StructuredLogger()


def info(message: str, **kwargs: Any) -> None:
    logger.info(message, **kwargs)


def error(message: str, **kwargs: Any) -> None:
    logger.error(message, **kwargs)
