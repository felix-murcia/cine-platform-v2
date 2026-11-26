"""Configuración de logging estructurado"""
import json
import logging
import sys
from typing import Any, Dict

from src.shared.kernel.clock import utcnow


class StructuredLogger:
    """Logger estructurado para JSON"""
    def __init__(self, name: str):
        self._logger = logging.getLogger(name)
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(logging.Formatter('%(message)s'))
        self._logger.addHandler(handler)
        self._logger.setLevel(logging.INFO)

    def _format_message(self, level: str, message: str, **kwargs: Any) -> str:
        log_data: Dict[str, Any] = {
            "timestamp": utcnow().isoformat(),
            "level": level,
            "message": message,
            "service": "cine-platform-v2",
        }
        log_data.update(kwargs)
        return json.dumps(log_data, default=str)

    def info(self, message: str, **kwargs: Any) -> None:
        self._logger.info(self._format_message("INFO", message, **kwargs))

    def error(self, message: str, **kwargs: Any) -> None:
        self._logger.error(self._format_message("ERROR", message, **kwargs))

    def warning(self, message: str, **kwargs: Any) -> None:
        self._logger.warning(self._format_message("WARNING", message, **kwargs))

    def debug(self, message: str, **kwargs: Any) -> None:
        self._logger.debug(self._format_message("DEBUG", message, **kwargs))


def get_logger(name: str = "cine-platform-v2") -> StructuredLogger:
    return StructuredLogger(name)