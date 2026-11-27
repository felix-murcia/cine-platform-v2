"""Caso de uso US-052: Listar torrents de Transmission."""

from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient


class ListTorrentsUseCase:
    """Lista los torrents gestionados por Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(
        self, ids: list[int] | None = None, status: str = "all"
    ) -> list[Torrent]:
        """
        Obtiene la lista de torrents (todos o por IDs).

        Args:
            ids: IDs específicos o None para todos.
            status: all, completed (descarga terminada) o active (en curso).

        Returns:
            Lista de entidades Torrent.
        """
        torrents = self._client.get_torrents(ids=ids)
        if status == "all":
            return torrents
        if status == "completed":
            return [t for t in torrents if t.progress >= 1.0]
        return [
            t
            for t in torrents
            if t.progress < 1.0 and t.status in ("downloading", "seeding")
        ]
