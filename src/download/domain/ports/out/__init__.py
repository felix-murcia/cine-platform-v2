"""Puerto de salida - Cliente de torrents (Transmission)."""

from abc import ABC, abstractmethod
from collections.abc import Sequence

from src.download.domain.models import OptimizationTrace, Torrent


class ITorrentClient(ABC):
    """Puerto para gestionar descargas de Transmission.

    Dependencias apuntan al dominio: este puerto no conoce Transmission.
    """

    @abstractmethod
    def add_torrent(
        self,
        source: str,
        category: str | None = None,
        download_dir: str | None = None,
        paused: bool = False,
    ) -> dict:
        """Añade un torrent o magnet a la cola de descargas."""

    @abstractmethod
    def get_torrents(self, ids: list[int] | None = None) -> list[Torrent]:
        """Obtiene la lista de torrents (todos o por IDs)."""

    @abstractmethod
    def get_torrent(self, torrent_id: int) -> Torrent | None:
        """Obtiene un torrent concreto por ID."""

    @abstractmethod
    def remove_torrent(self, torrent_id: int, delete_files: bool = False) -> bool:
        """Elimina un torrent. Opcionalmente borra los archivos descargados."""

    @abstractmethod
    def stop_torrent(self, torrent_id: int) -> bool:
        """Detiene un torrent."""

    @abstractmethod
    def start_torrent(self, torrent_id: int) -> bool:
        """Reanuda un torrent."""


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


class IDownloadedFilesRemover(ABC):
    """Puerto para borrar los archivos originales de una descarga.

    La implementación debe negarse a borrar cualquier ruta fuera de la raíz
    de descargas o dentro de la biblioteca de películas.
    """

    @abstractmethod
    def remove(self, download_dir: str, files: list[dict]) -> list[str]:
        """Borra los archivos indicados y devuelve las rutas eliminadas."""


class ICategoryFolders(ABC):
    """Puerto para consultar las categorías disponibles."""

    @abstractmethod
    def list_categories(self) -> list[str]:
        """Nombres de las categorías existentes."""
