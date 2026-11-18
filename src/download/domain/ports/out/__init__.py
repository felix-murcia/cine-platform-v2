"""Puerto de salida - Cliente de torrents (Transmission)."""
from typing import List, Optional, Sequence

from src.download.domain.models import OptimizationTrace, Torrent


class ITorrentClient:
    """Puerto para gestionar descargas de Transmission.

    Dependencias apuntan al dominio: este puerto no conoce Transmission.
    """

    def add_torrent(
        self,
        source: str,
        category: Optional[str] = None,
        download_dir: Optional[str] = None,
        paused: bool = False,
    ) -> dict:
        """Añade un torrent o magnet a la cola de descargas."""
        ...

    def get_torrents(self, ids: Optional[List[int]] = None) -> List[Torrent]:
        """Obtiene la lista de torrents (todos o por IDs)."""
        ...

    def get_torrent(self, torrent_id: int) -> Optional[Torrent]:
        """Obtiene un torrent concreto por ID."""
        ...

    def remove_torrent(self, torrent_id: int, delete_files: bool = False) -> bool:
        """Elimina un torrent. Opcionalmente borra los archivos descargados."""
        ...

    def stop_torrent(self, torrent_id: int) -> bool:
        """Detiene un torrent."""
        ...

    def start_torrent(self, torrent_id: int) -> bool:
        """Reanuda un torrent."""
        ...


class IDownloadTraceRepository:
    """Puerto para localizar y purgar los rastros en BD de una descarga."""

    def list_by_torrent(
        self, torrent_id: str, filename: Optional[str] = None
    ) -> List[OptimizationTrace]:
        """Jobs de optimización que pertenecen a esa descarga."""
        ...

    def cancel(self, job_id: str) -> bool:
        """Cancela un job activo (incluido el proceso de ffmpeg)."""
        ...

    def delete_many(self, job_ids: Sequence[str]) -> int:
        """Borra las filas de los jobs indicados. Devuelve cuántas borró."""
        ...


class IDownloadedFilesRemover:
    """Puerto para borrar los archivos originales de una descarga.

    La implementación debe negarse a borrar cualquier ruta fuera de la raíz
    de descargas o dentro de la biblioteca de películas.
    """

    def remove(self, download_dir: str, files: List[dict]) -> List[str]:
        """Borra los archivos indicados y devuelve las rutas eliminadas."""
        ...
