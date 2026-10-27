"""Puertos de salida - Servicios del reproductor"""
from typing import Optional


class IFileFinder:
    """Puerto para localizar archivos multimedia en el almacenamiento."""

    def file_exists(self, path: str) -> bool: ...

    def get_file_size(self, path: str) -> int: ...

    def find_file(self, path: str) -> Optional[str]: ...