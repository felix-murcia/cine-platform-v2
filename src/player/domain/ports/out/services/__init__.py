"""Puertos de salida - Servicios del reproductor"""

from abc import ABC, abstractmethod

from src.player.domain.ports.out.services.media_storage import (
    IMediaStorage,
    MediaFile,
)


class IFileFinder(ABC):
    """Puerto para localizar archivos multimedia en el almacenamiento."""

    @abstractmethod
    def file_exists(self, path: str) -> bool: ...

    @abstractmethod
    def get_file_size(self, path: str) -> int: ...

    @abstractmethod
    def find_file(self, path: str) -> str | None: ...


__all__ = ["IFileFinder", "IMediaStorage", "MediaFile"]
