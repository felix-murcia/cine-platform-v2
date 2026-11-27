"""Puertos para seguir una codificación en segundo plano."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Protocol


class EngineMonitor(Protocol):
    """Consulta del motor para un único hilo."""

    def get_status(self, process_id: str) -> dict | None: ...

    def close(self) -> None: ...


class IBackgroundRunner(ABC):
    @abstractmethod
    def run(self, task: Callable[..., None], *args: object) -> None:
        """Ejecuta la tarea sin bloquear al llamante."""
