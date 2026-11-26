"""Caso de uso US-051: Añadir un torrent a Transmission."""

from src.download.domain.ports.out import ITorrentClient
from src.shared.exceptions import ValidationException


class AddTorrentUseCase:
    """Añade un torrent o magnet a la cola de descargas de Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(
        self,
        source: str,
        category: str | None = None,
        download_dir: str | None = None,
        paused: bool = False,
    ) -> dict:
        """
        Añade un torrent o magnet.

        Args:
            source: URL magnet, URL .torrent o path local.
            category: Categoría para organizar la descarga.
            download_dir: Directorio de descarga.
            paused: Si True, inicia pausado.

        Returns:
            Diccionario con id, nombre, hash, categoría y directorio.
        """
        source = (source or "").strip()
        if not source:
            raise ValidationException("source no puede estar vacío")
        return self._client.add_torrent(
            source=source,
            category=category,
            download_dir=download_dir,
            paused=paused,
        )
