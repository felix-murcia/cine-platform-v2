"""Servicio de aplicación: streaming de ficheros multimedia con soporte Range (RFC 7233).

Calcula rangos RFC 7233 y prepara la lectura por chunks del fichero sin cargarlo
completo en memoria. No depende de frameworks HTTP: el adaptador de entrada
traduce el resultado a una respuesta HTTP concreta.
"""

from collections.abc import Iterator
from dataclasses import dataclass

from src.player.domain.ports.out.services import MediaFile
from src.shared.exceptions import NotFoundException
from src.shared.kernel.files import IFileSystem

CHUNK_SIZE = 64 * 1024  # 64 KB por lectura


@dataclass(frozen=True)
class PreparedStream:
    """Resultado preparado para servir un stream con soporte Range."""

    status_code: int
    headers: dict[str, str]
    file_path: str | None = None
    start: int = 0
    end: int = -1
    body: bytes | None = None

    @property
    def is_stream(self) -> bool:
        return self.body is None and self.file_path is not None


class MediaStreamService:
    """Coordina la resolución de fichero, el cálculo de rango y el stream."""

    def __init__(self, files: IFileSystem):
        self._files = files

    def prepare_stream(
        self,
        media_file: MediaFile,
        range_header: str | None = None,
    ) -> PreparedStream:
        """Prepara la respuesta de streaming con soporte Range.

        Args:
            media_file: Archivo multimedia ya resuelto (path, size, mime_type).
            range_header: Cabecera Range opcional.

        Returns:
            PreparedStream con estado, cabeceras y datos para leer por chunks.

        Raises:
            NotFoundException: si el fichero no existe.
        """
        file_path = media_file.path
        file_size = media_file.size
        content_type = media_file.mime_type or "video/mp4"

        if not self._files.is_file(file_path):
            raise NotFoundException("Archivo", file_path)

        start, end, status_code = self._parse_range(range_header, file_size)

        if status_code == 416:
            return PreparedStream(
                status_code=416,
                headers={
                    "Accept-Ranges": "bytes",
                    "Content-Range": f"bytes */{file_size}",
                    "Content-Length": "0",
                    "Content-Type": content_type,
                },
                body=b"",
            )

        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(end - start + 1),
            "Content-Type": content_type,
        }
        if status_code == 206:
            headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"

        return PreparedStream(
            status_code=status_code,
            headers=headers,
            file_path=file_path,
            start=start,
            end=end,
        )

    # Backward-compatible alias kept for call sites not yet migrated.
    def stream_with_file(
        self, media_file: MediaFile, range_header: str | None = None
    ) -> PreparedStream:
        return self.prepare_stream(media_file, range_header)

    # ------------------------------------------------------------------
    # Calculo de rango (RFC 7233)
    # ------------------------------------------------------------------

    def _parse_range(
        self, range_header: str | None, file_size: int
    ) -> tuple[int, int, int]:
        """Devuelve (start, end, status_code) segun el encabezado Range.

        Reglas RFC 7233:
        - Sin Range -> 200, rango completo.
        - bytes=start-end -> 206, end clampeado al tamanio del fichero.
        - bytes=start- -> 206, desde start hasta el final.
        - bytes=-suffix -> 206, los ultimos sufixo bytes.
        - start > tamanio-1 -> 416 (Rango no satisfacible).
        - Multi-range (coma) -> 200 completo (B1 no soporta multipart).
        """
        if file_size <= 0:
            return 0, 0, 416

        if not range_header or not range_header.lower().startswith("bytes="):
            return 0, file_size - 1, 200

        rng = range_header[len("bytes=") :].strip()

        # Multi-range: B1 no lo soporta, se devuelve 200 completo.
        if "," in rng:
            return 0, file_size - 1, 200

        if rng.startswith("-"):
            # Sufijo: bytes=-N
            try:
                suffix = int(rng[1:])
            except ValueError:
                return 0, file_size - 1, 200
            if suffix <= 0:
                return 0, file_size - 1, 200
            start = max(0, file_size - suffix)
            return start, file_size - 1, 206

        if "-" not in rng:
            return 0, file_size - 1, 200

        start_str, end_str = rng.split("-", 1)
        try:
            start = int(start_str) if start_str else 0
        except ValueError:
            return 0, file_size - 1, 200

        if end_str:
            try:
                end = int(end_str)
            except ValueError:
                return 0, file_size - 1, 200
        else:
            end = file_size - 1

        # 416: el inicio esta mas alla o igual al tamanio del fichero.
        if start >= file_size:
            return 0, file_size - 1, 416

        # Clampeo: si el fin excede el tamanio, se clampe al ultimo byte.
        end = min(end, file_size - 1)
        return start, end, 206

    # ------------------------------------------------------------------
    # Lectura por chunks del fichero
    # ------------------------------------------------------------------

    def iter_file_chunks(self, file_path: str, start: int, end: int) -> Iterator[bytes]:
        """Generador que lee el fichero por chunks entre start e end (inclusive)."""
        remaining = end - start + 1
        with self._files.open_read(file_path) as f:
            f.seek(start)
            while remaining > 0:
                to_read = min(CHUNK_SIZE, remaining)
                data = f.read(to_read)
                if not data:
                    break
                remaining -= len(data)
                yield data
