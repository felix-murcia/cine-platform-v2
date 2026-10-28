"""Caso de uso US-052: Listar torrents de Transmission."""
from typing import List, Optional

from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient


class ListTorrentsUseCase:
    """Lista los torrents gestionados por Transmission."""

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(self, ids: Optional[List[int]] = None) -> List[Torrent]:
        """
        Obtiene la lista de torrents (todos o por IDs).

        Args:
            ids: IDs específicos o None para todos.

        Returns:
            Lista de entidades Torrent.
        """
        return self._client.get_torrents(ids=ids)
