"""Puerto de salida - Almacenamiento multimedia (Media Storage)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class MediaFile:
    """Representa un archivo multimedia localizado."""

    path: str
    size: int
    mime_type: str


class IMediaStorage(ABC):
    """Puerto para localizar y acceder a archivos multimedia.

    Implementaciones: FilesystemMediaStorage, S3MediaStorage, etc.

    La entidad del dominio (Movie/Episode) ya conoce su ruta relativa.
    Este puerto resuelve esa ruta a un archivo físico completo.
    """

    @abstractmethod
    def resolve(self, relative_path: str) -> MediaFile | None:
        """Resuelve una ruta relativa a un archivo físico completo.

        Args:
            relative_path: Ruta relativa almacenada en la entidad (ej. "movies/archivo.mkv").

        Returns:
            MediaFile con path absoluto, size, mime_type, o None si no existe.
        """

    @abstractmethod
    def file_exists(self, path: str) -> bool:
        """Verifica si un archivo existe en la ruta absoluta dada."""

    @abstractmethod
    def get_file_size(self, path: str) -> int:
        """Obtiene el tamaño del archivo en bytes."""

    @abstractmethod
    def guess_mime_type(self, path: str) -> str:
        """Adivina el tipo MIME basado en la extensión."""
