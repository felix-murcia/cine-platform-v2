"""Servicio de aplicación: streaming de ficheros multimedia con soporte Range (RFC 7233).

Resuelve la ruta del fichero, valida el identificador (protección contra path traversal),
valida el tipo de medio, calcula el rango solicitado y construye una respuesta
Starlette ``StreamingResponse`` que lee el fichero por chunks (sin cargarlo entero
en memoria).

Este servicio no gestiona autenticación: el token de stream se valida en el endpoint
público (bloque B1, paso 3). Se expone como función interna para poder probar el
servicio de Range sin exponer un endpoint sin auth.
"""
import os
import uuid
from typing import Optional

from fastapi import HTTPException, status
from starlette.responses import Response, StreamingResponse

from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IFileFinder

CHUNK_SIZE = 64 * 1024  # 64 KB por lectura


class MediaStreamService:
    """Coordina la resolución de fichero, el calculo de rango y la respuesta streaming."""

    def __init__(self, file_finder: IFileFinder, base_path: str = ""):
        self._file_finder = file_finder
        self._base_path = base_path

    def stream(
        self,
        media_type: str,
        media_id: str,
        range_header: Optional[str] = None,
    ) -> Response:
        """Devuelve una respuesta con soporte Range para el fichero solicitado.

        Raises:
            HTTPException 400: media_type o media_id no validos.
            HTTPException 404: fichero no encontrado.
        """
        # 1. Validar media_type contra el dominio (movie / episode).
        try:
            MediaType(media_type)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"media_type no valido: {media_type}",
            )

        # 2. Validar media_id como UUID. Protege contra path traversal:
        #    un valor como "../../etc/passwd" no es un UUID y se rechaza antes
        #    de construir la ruta del sistema de archivos.
        try:
            uuid.UUID(media_id)
        except (ValueError, AttributeError):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"media_id no valido: {media_id}",
            )

        # 3. Construir la ruta y verificar existencia.
        file_path = os.path.join(self._base_path, media_type, f"{media_id}.mp4")
        if not self._file_finder.file_exists(file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Archivo no encontrado",
            )

        file_size = self._file_finder.get_file_size(file_path)

        # 4. Calcular el rango (start, end) y el status HTTP.
        start, end, status_code = self._parse_range(range_header, file_size)

        # 5. Construir la respuesta streaming (lectura por chunks, nunca en memoria completa).
        #    Para 416 no se lee el fichero: body vacio, Content-Length: 0.
        if status_code == 416:
            return Response(
                content=b"",
                status_code=status_code,
                headers={
                    "Accept-Ranges": "bytes",
                    "Content-Range": f"bytes */{file_size}",
                    "Content-Length": "0",
                    "Content-Type": "video/mp4",
                },
            )

        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(end - start + 1),
            "Content-Type": "video/mp4",
        }
        if status_code == 206:
            headers["Content-Range"] = f"bytes {start}-{end}/{file_size}"

        return StreamingResponse(
            self._iter_file_chunks(file_path, start, end),
            status_code=status_code,
            headers=headers,
        )

    # ------------------------------------------------------------------
    # Calculo de rango (RFC 7233)
    # ------------------------------------------------------------------

    def _parse_range(
        self, range_header: Optional[str], file_size: int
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
        if not range_header or not range_header.lower().startswith("bytes="):
            return 0, file_size - 1, 200

        rng = range_header[len("bytes="):].strip()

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

    @staticmethod
    def _iter_file_chunks(file_path: str, start: int, end: int):
        """Generador que lee el fichero por chunks entre start e end (inclusive)."""
        remaining = end - start + 1
        with open(file_path, "rb") as f:
            f.seek(start)
            while remaining > 0:
                to_read = min(CHUNK_SIZE, remaining)
                data = f.read(to_read)
                if not data:
                    break
                remaining -= len(data)
                yield data
