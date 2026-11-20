"""Caso de uso US-054: Detener un torrent de Transmission."""

from src.download.domain.ports.out import ITorrentClient


class StopTorrentUseCase:
    """Detiene un torrent de Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(self, torrent_id: int) -> bool:
        """
        Detiene un torrent.

        Args:
            torrent_id: ID del torrent.

        Returns:
            True si se detuvo.
        """
        return self._client.stop_torrent(torrent_id=torrent_id)
