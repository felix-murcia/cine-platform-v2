"""Puerto para servicio de posters (descarga y conversión a AVIF)."""
from typing import Optional


class IPosterService:
    """Puerto para descargar un póster desde una URL y convertirlo a AVIF.

    El dominio no conoce PIL, httpx ni formatos de imagen. Este puerto
    expone una operación simple: dada una URL de imagen, devolver los bytes
    del póster ya convertido a AVIF, listos para almacenarse en la BD.
    """

    def download_and_convert_to_avif(self, url: str) -> Optional[bytes]:
        """Descarga la imagen de ``url`` y la convierte a AVIF.

        Args:
            url: URL pública de la imagen (p. ej. poster de IMDB).

        Returns:
            Bytes de la imagen en formato AVIF, o None si no se pudo
            descargar o convertir.
        """
        ...