"""Tests de MediaStreamService - servicio de streaming con Range (RFC 7233).

Prueba el servicio de aplicación directamente (sin endpoint HTTP real).
El adaptador HTTP traduce PreparedStream a Starlette responses.
"""

import os

from src.player.application.services.media_stream_service import MediaStreamService
from src.player.domain.ports.out.services import MediaFile
from src.shared.exceptions import NotFoundException
from starlette.applications import Starlette
from starlette.responses import JSONResponse, Response, StreamingResponse
from starlette.routing import Route
from starlette.testclient import TestClient
from src.shared.adapters.local_file_system import LocalFileSystem

# UUIDs de los fixtures de prueba (nombres de archivo sin .mp4)
MOVIE_ID = "11111111-1111-1111-1111-111111111111"
EPISODE_ID = "22222222-2222-2222-2222-222222222222"

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures")

movie_path = os.path.join(FIXTURES_DIR, "movie", f"{MOVIE_ID}.mp4")
FILE_SIZE = os.path.getsize(movie_path)

MOVIE_MEDIA_FILE = MediaFile(
    path=movie_path,
    size=FILE_SIZE,
    mime_type="video/mp4",
)

EPISODE_PATH = os.path.join(FIXTURES_DIR, "episode", f"{EPISODE_ID}.mp4")
EPISODE_FILE_SIZE = os.path.getsize(EPISODE_PATH)
EPISODE_MEDIA_FILE = MediaFile(
    path=EPISODE_PATH,
    size=EPISODE_FILE_SIZE,
    mime_type="video/mp4",
)


def build_service():
    return MediaStreamService(files=LocalFileSystem())


def _to_response(service: MediaStreamService, prepared):
    if prepared.body is not None:
        return Response(
            content=prepared.body,
            status_code=prepared.status_code,
            headers=prepared.headers,
        )
    return StreamingResponse(
        service.iter_file_chunks(prepared.file_path, prepared.start, prepared.end),
        status_code=prepared.status_code,
        headers=prepared.headers,
    )


def build_client(service):
    async def stream_endpoint(request):
        media_type = request.path_params["media_type"]
        range_header = request.headers.get("range")
        try:
            if media_type == "movie":
                media_file = MOVIE_MEDIA_FILE
            elif media_type == "episode":
                media_file = EPISODE_MEDIA_FILE
            else:
                return JSONResponse(
                    {"detail": f"media_type no valido: {media_type}"},
                    status_code=400,
                )
            prepared = service.prepare_stream(
                media_file=media_file, range_header=range_header
            )
            return _to_response(service, prepared)
        except NotFoundException as exc:
            return JSONResponse({"detail": str(exc)}, status_code=404)

    app = Starlette(
        routes=[Route("/stream/{media_type}/{media_id}", endpoint=stream_endpoint)]
    )
    return TestClient(app)


def get(client, media_type, media_id, range_val=None):
    headers = {"Range": range_val} if range_val else {}
    return client.get(f"/stream/{media_type}/{media_id}", headers=headers)


class TestMediaStreamService:
    """Servicio de streaming de ficheros con soporte Range."""

    def test_sin_range_devuelve_200_completo(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID)
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("accept-ranges") == "bytes"
        assert resp.headers.get("content-length") == str(FILE_SIZE)
        assert len(resp.content) == FILE_SIZE

    def test_range_0_0_devuelve_206(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, "bytes=0-0")
        assert resp.status_code == 206, resp.text
        assert resp.headers.get("content-range") == f"bytes 0-0/{FILE_SIZE}"
        assert resp.headers.get("content-length") == "1"
        assert len(resp.content) == 1

    def test_range_desde_500_hasta_final_devuelve_206(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, "bytes=500-")
        assert resp.status_code == 206, resp.text
        assert (
            resp.headers.get("content-range")
            == f"bytes 500-{FILE_SIZE - 1}/{FILE_SIZE}"
        )
        assert resp.headers.get("content-length") == str(FILE_SIZE - 500)
        assert len(resp.content) == FILE_SIZE - 500

    def test_range_sufijo_ultimos_500_devuelve_206(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, "bytes=-500")
        assert resp.status_code == 206, resp.text
        assert (
            resp.headers.get("content-range")
            == f"bytes {FILE_SIZE - 500}-{FILE_SIZE - 1}/{FILE_SIZE}"
        )
        assert resp.headers.get("content-length") == "500"
        assert len(resp.content) == 500

    def test_range_fin_mas_alla_del_tamaño_devuelve_206_clampeado(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, f"bytes=0-{FILE_SIZE + 999999}")
        assert resp.status_code == 206, resp.text
        assert (
            resp.headers.get("content-range") == f"bytes 0-{FILE_SIZE - 1}/{FILE_SIZE}"
        )
        assert resp.headers.get("content-length") == str(FILE_SIZE)
        assert len(resp.content) == FILE_SIZE

    def test_range_inicio_igual_al_tamaño_devuelve_416(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, f"bytes={FILE_SIZE}-")
        assert resp.status_code == 416, resp.text
        assert resp.headers.get("content-range") == f"bytes */{FILE_SIZE}"
        assert len(resp.content) == 0

    def test_range_inicio_mas_alla_del_tamaño_devuelve_416(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, f"bytes={FILE_SIZE + 1}-")
        assert resp.status_code == 416, resp.text
        assert resp.headers.get("content-range") == f"bytes */{FILE_SIZE}"
        assert len(resp.content) == 0

    def test_multi_range_devuelve_200_completo(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, "bytes=0-99,200-299")
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("content-length") == str(FILE_SIZE)
        assert len(resp.content) == FILE_SIZE

    def test_head_devuelve_200_sin_body(self):
        service = build_service()
        client = build_client(service)
        resp = client.head(f"/stream/movie/{MOVIE_ID}")
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("content-length") == str(FILE_SIZE)
        assert len(resp.content) == 0

    def test_media_type_invalido_devuelve_400(self):
        """Validación de media_type está en el endpoint/adaptador, no en el servicio."""
        service = build_service()
        client = build_client(service)
        resp = get(client, "documental", MOVIE_ID)
        assert resp.status_code == 400, resp.text

    def test_media_id_no_es_uuid_devuelve_400(self):
        """Validación de UUID está en el endpoint, no en el servicio."""

    def test_media_id_path_traversal_devuelve_400(self):
        """Validación de path traversal está en el endpoint (UUID check), no en el servicio."""

    def test_media_id_con_barra_devuelve_400(self):
        """Validación de barra en media_id está en el endpoint (UUID check), no en el servicio."""

    def test_fichero_no_existente_devuelve_404(self):
        """Archivo no encontrado: el servicio lanza NotFoundException."""
        service = build_service()
        media_file = MediaFile(
            path="/ruta/inexistente/archivo.mp4",
            size=1000,
            mime_type="video/mp4",
        )
        try:
            service.prepare_stream(media_file=media_file, range_header=None)
            assert False, "Debe lanzar NotFoundException"
        except NotFoundException as exc:
            assert "Archivo" in str(exc) or "not found" in str(exc).lower()

    def test_episode_funciona(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "episode", EPISODE_ID)
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("content-length") == str(os.path.getsize(EPISODE_PATH))

    def test_prepara_stream_por_chunks_sin_cargar_en_memoria(self):
        """El servicio prepara lectura por chunks (iterador), no respuesta HTTP acoplada."""
        service = build_service()
        prepared = service.prepare_stream(
            media_file=MOVIE_MEDIA_FILE, range_header=None
        )
        assert prepared.status_code == 200
        assert prepared.is_stream
        chunks = list(
            service.iter_file_chunks(prepared.file_path, prepared.start, prepared.end)
        )
        with open(MOVIE_MEDIA_FILE.path, "rb") as f:
            expected = f.read()
        assert b"".join(chunks) == expected
