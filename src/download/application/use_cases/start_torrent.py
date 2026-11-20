"""Caso de uso US-055: Reanudar un torrent de Transmission."""

from src.download.domain.ports.out import ITorrentClient


class StartTorrentUseCase:
    """Reanuda un torrent de Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(self, torrent_id: int) -> bool:
        """
        Reanuda un torrent.

        Args:
            torrent_id: ID del torrent.

        Returns:
            True si se reanudó.
        """
        return self._client.start_torrent(torrent_id=torrent_id)
