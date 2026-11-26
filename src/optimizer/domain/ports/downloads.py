"""Lo que el optimizador necesita de las descargas (ADR-024).

Tipado estructural: el optimizador no importa el contexto download.
"""

from typing import Protocol


class DownloadedTorrent(Protocol):
    download_dir: str | None
    files: list[dict]


class ITorrentRemoval(Protocol):
    def get_torrent(self, torrent_id: int) -> DownloadedTorrent | None: ...

    def remove_torrent(self, torrent_id: int, delete_files: bool = False) -> bool: ...


class IDownloadedFilesPurger(Protocol):
    def remove(self, download_dir: str, files: list[dict]) -> list[str]:
        """Borra los originales y devuelve las rutas eliminadas."""
