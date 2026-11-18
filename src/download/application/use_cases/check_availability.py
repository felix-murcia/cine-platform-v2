"""Caso de uso US-054: Verificar disponibilidad de torrents por hash."""
from typing import List

from src.download.domain.models import Torrent
from src.download.domain.ports.out import ITorrentClient


class CheckAvailabilityUseCase:
    """Indica cuales hashes estan disponibles (tienen seeders > 0).

    Un torrent se considera disponible si tiene rate_upload > 0,
    lo que indica actividad de subida y por tanto seeders conectados.
    """

    def __init__(self, client: ITorrentClient):
        self._client = client

    def execute(self, hashes: List[str]) -> dict:
        """Devuelve {"available": [...], "unavailable": [...]} para los hashes dados."""
        if not hashes:
            return {"available": [], "unavailable": []}

        torrents = self._client.get_torrents()
        by_hash: dict = {}
        for t in torrents:
            if t.hash_string:
                by_hash[t.hash_string] = t

        available: List[str] = []
        unavailable: List[str] = []
        for h in hashes:
            t = by_hash.get(h)
            if t is not None and t.rate_upload > 0:
                available.append(h)
            else:
                unavailable.append(h)

        return {"available": available, "unavailable": unavailable}
