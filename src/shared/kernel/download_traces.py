"""Rastros en BD de una descarga: los pide `download`, los guarda `optimizer`."""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizationTrace:
    """Rastro en BD de una optimización asociada a una descarga.

    El rastro pertenece a la descarga, no a la película: la copia optimizada
    vive en la biblioteca y es intocable.
    """

    id: str
    status: str
    torrent_id: str | None = None
    filename: str | None = None


class IDownloadTraceRepository(ABC):
    """Puerto para localizar y purgar los rastros en BD de una descarga."""

    @abstractmethod
    def list_by_torrent(
        self, torrent_id: str, filename: str | None = None
    ) -> list[OptimizationTrace]:
        """Jobs de optimización que pertenecen a esa descarga."""

    @abstractmethod
    def cancel(self, job_id: str) -> bool:
        """Cancela un job activo (incluido el proceso de ffmpeg)."""

    @abstractmethod
    def delete_many(self, job_ids: Sequence[str]) -> int:
        """Borra las filas de los jobs indicados. Devuelve cuántas borró."""
