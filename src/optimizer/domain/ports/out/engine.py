"""Puertos para seguir una codificación en segundo plano."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Protocol


# Lo que puede tardar el motor en aceptar una codificación
ENGINE_START_TIMEOUT_SECONDS = 600


class EngineMonitor(Protocol):
    """Consulta del motor para un único hilo."""

    def get_status(self, process_id: str) -> dict | None: ...

    def close(self) -> None: ...


class IBackgroundRunner(ABC):
    @abstractmethod
    def run(self, task: Callable[..., None], *args: object) -> None:
        """Ejecuta la tarea sin bloquear al llamante."""
