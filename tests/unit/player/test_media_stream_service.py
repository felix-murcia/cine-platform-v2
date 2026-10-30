"""Tests de MediaStreamService - servicio de streaming con Range (RFC 7233).

Probara el servicio de aplicacion directamente (sin endpoint publico, sin auth).
El endpoint publico nace en el bloque B1 paso 3 ya con autorizacion de stream.
"""
import os

from fastapi import HTTPException
from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from adapters.outgoing.services.file_finder import FileFinder
from src.player.application.services.media_stream_service import MediaStreamService

# UUIDs de los fixtures de prueba (nombres de archivo sin .mp4)
MOVIE_ID = "11111111-1111-1111-1111-111111111111"
EPISODE_ID = "22222222-2222-2222-2222-222222222222"

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures")
MOVIE_ID = "11111111-1111-1111-1111-111111111111"
EPISODE_ID = "22222222-2222-2222-2222-222222222222"

# Tamano real del fixture de streaming (bytes), leido del fichero en lugar
# de hardcodear (evita que los tests fallen si el fixture cambia).
movie_path = os.path.join(FIXTURES_DIR, "movie", f"{MOVIE_ID}.mp4")
FILE_SIZE = os.path.getsize(movie_path)


def build_service():
    file_finder = FileFinder(base_path=FIXTURES_DIR)
    return MediaStreamService(file_finder=file_finder, base_path=FIXTURES_DIR)


def build_client(service):
    async def stream_endpoint(request):
        media_type = request.path_params["media_type"]
        media_id = request.path_params["media_id"]
        range_header = request.headers.get("range")
        try:
            return service.stream(media_type, media_id, range_header)
        except HTTPException as exc:
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)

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
        assert resp.headers.get("content-range") == f"bytes 500-{FILE_SIZE - 1}/{FILE_SIZE}"
        assert resp.headers.get("content-length") == str(FILE_SIZE - 500)
        assert len(resp.content) == FILE_SIZE - 500

    def test_range_sufijo_ultimos_500_devuelve_206(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, "bytes=-500")
        assert resp.status_code == 206, resp.text
        assert resp.headers.get("content-range") == f"bytes {FILE_SIZE - 500}-{FILE_SIZE - 1}/{FILE_SIZE}"
        assert resp.headers.get("content-length") == "500"
        assert len(resp.content) == 500

    def test_range_fin_mas_alla_del_tamaño_devuelve_206_clampeado(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", MOVIE_ID, f"bytes=0-{FILE_SIZE + 999999}")
        assert resp.status_code == 206, resp.text
        assert resp.headers.get("content-range") == f"bytes 0-{FILE_SIZE - 1}/{FILE_SIZE}"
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
        service = build_service()
        client = build_client(service)
        resp = get(client, "documental", MOVIE_ID)
        assert resp.status_code == 400, resp.text

    def test_media_id_no_es_uuid_devuelve_400(self):
        """media_id que no es UUID -> 400 (pasa el routing de Starlette, se rechaza en el servicio)."""
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", "not-a-uuid")
        assert resp.status_code == 400, resp.text

    def test_media_id_path_traversal_devuelve_400(self):
        """Path traversal: '../../etc/passwd' no es UUID, se rechaza antes de tocar el FS.
        Llamada directa al servicio (sin TestClient) porque Starlette's routing
        rechaza '..' en path params antes de llegar al endpoint."""
        service = build_service()
        try:
            service.stream("movie", "../../etc/passwd", None)
            assert False, "Debe lanzar HTTPException 400"
        except HTTPException as exc:
            assert exc.status_code == 400, exc.detail

    def test_media_id_con_barra_devuelve_400(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "movie", "foo/../bar")
        assert resp.status_code == 400, resp.text

    def test_fichero_no_existente_devuelve_404(self):
        service = build_service()
        client = build_client(service)
        inexistente = "00000000-0000-0000-0000-000000000000"
        resp = get(client, "movie", inexistente)
        assert resp.status_code == 404, resp.text

    def test_episode_funciona(self):
        service = build_service()
        client = build_client(service)
        resp = get(client, "episode", EPISODE_ID)
        assert resp.status_code == 200, resp.text
        # Lee el tamaño real del fichero de episodio en lugar de hardcodear
        # FILE_SIZE (que es el tamaño del movie, 127374).
        episode_path = os.path.join(FIXTURES_DIR, "episode", f"{EPISODE_ID}.mp4")
        assert resp.headers.get("content-length") == str(os.path.getsize(episode_path))

    def test_usa_streaming_response_no_carga_en_memoria(self):
        """Revision de codigo: MediaStreamService devuelve StreamingResponse (Starlette),
        que lee el fichero por chunks. No usa open(...).read() completo."""
        service = build_service()
        response = service.stream("movie", MOVIE_ID, None)
        from starlette.responses import StreamingResponse as SR

        assert isinstance(response, SR), "Debe devolver StreamingResponse (streaming por chunks)"
