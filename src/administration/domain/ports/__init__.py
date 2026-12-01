"""Puertos de salida del panel de administración."""

from collections.abc import Sequence
from typing import Any, Protocol


class StatisticsSource(Protocol):
    def count_movies(self) -> int: ...

    def count_series(self) -> int: ...

    def count_users(self) -> int: ...

    def count_completed_optimizations(self) -> int: ...


class CatalogSync(Protocol):
    def execute(self) -> dict[str, Any]:
        """Sincroniza el catálogo y devuelve el resumen, sin confirmar."""


class OptimizationActivity(Protocol):
    def active_jobs(self, limit: int) -> Sequence[Any]: ...

    def history(self, limit: int) -> Sequence[dict[str, Any]]: ...


class SubtitleAutoSync(Protocol):
    def execute(
        self, media_type: str, media_id: str, language: str, force: bool = False
    ) -> str | None: ...


class SyncedSubtitles(Protocol):
    def execute(self, language: str = "es") -> list[str]: ...
