"""Puerto para servicio de posters (descarga y conversión a AVIF)."""

from abc import ABC, abstractmethod


class IPosterService(ABC):
    """Puerto para descargar un póster desde una URL y convertirlo a AVIF.

    El dominio no conoce PIL, httpx ni formatos de imagen. Este puerto
    expone una operación simple: dada una URL de imagen, devolver los bytes
    del póster ya convertido a AVIF, listos para almacenarse en la BD.
    """

    @abstractmethod
    async def download_and_convert_to_avif(self, url: str) -> bytes | None:
        """Descarga la imagen de ``url`` y la convierte a AVIF.

        Args:
            url: URL pública de la imagen (p. ej. poster de IMDB).

        Returns:
            Bytes de la imagen en formato AVIF, o None si no se pudo
            descargar o convertir.
        """
