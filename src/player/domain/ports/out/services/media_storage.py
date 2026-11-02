"""Puerto de salida - Almacenamiento multimedia (Media Storage)."""
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class MediaFile:
    """Representa un archivo multimedia localizado."""
    path: str
    size: int
    mime_type: str


class IMediaStorage:
    """Puerto para localizar y acceder a archivos multimedia.

    Implementaciones: FilesystemMediaStorage, S3MediaStorage, etc.

    La entidad del dominio (Movie/Episode) ya conoce su ruta relativa.
    Este puerto resuelve esa ruta a un archivo físico completo.
    """

    def resolve(self, relative_path: str) -> Optional[MediaFile]:
        """Resuelve una ruta relativa a un archivo físico completo.

        Args:
            relative_path: Ruta relativa almacenada en la entidad (ej. "movies/archivo.mkv").

        Returns:
            MediaFile con path absoluto, size, mime_type, o None si no existe.
        """
        ...

    def file_exists(self, path: str) -> bool:
        """Verifica si un archivo existe en la ruta absoluta dada."""
        ...

    def get_file_size(self, path: str) -> int:
        """Obtiene el tamaño del archivo en bytes."""
        ...

    def guess_mime_type(self, path: str) -> str:
        """Adivina el tipo MIME basado en la extensión."""
        ...