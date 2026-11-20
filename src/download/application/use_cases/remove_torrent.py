"""Caso de uso US-053: Eliminar un torrent de Transmission."""

from src.download.domain.ports.out import ITorrentClient


class RemoveTorrentUseCase:
    """Elimina un torrent de Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(self, torrent_id: int, delete_files: bool = False) -> bool:
        """
        Elimina un torrent.

        Args:
            torrent_id: ID del torrent.
            delete_files: Si True, elimina también los archivos descargados.

        Returns:
            True si se eliminó (o ya no existía).
        """
        return self._client.remove_torrent(
            torrent_id=torrent_id, delete_files=delete_files
        )
