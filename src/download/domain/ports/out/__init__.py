"""Puerto de salida - Cliente de torrents (Transmission)."""
from typing import List, Optional

from src.download.domain.models import Torrent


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
