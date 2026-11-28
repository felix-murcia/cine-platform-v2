"""Puertos para localizar el vídeo que se va a optimizar."""

from abc import ABC, abstractmethod
from typing import Protocol


class IInputFiles(ABC):
    @abstractmethod
    def is_file(self, path: str | None) -> bool:
        """True si ffmpeg puede leer la ruta como un fichero."""

    @abstractmethod
    def find_by_name(self, filename: str) -> str | None:
        """Busca el vídeo por nombre en las carpetas de descarga."""


class TorrentSummary(Protocol):
    name: str
    download_dir: str | None
    files: list[dict]


class TorrentFiles(Protocol):
    """Lo que el optimizador necesita saber de un torrent."""

    def get_torrent(self, torrent_id: int) -> TorrentSummary | None: ...

    def get_torrent_file_path(self, torrent_id: int, filename: str) -> str | None: ...
