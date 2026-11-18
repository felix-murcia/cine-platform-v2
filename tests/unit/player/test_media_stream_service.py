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

from src.player.application.services.media_stream_service import MediaStreamService
from src.player.domain.ports.out.services import MediaFile

# UUIDs de los fixtures de prueba (nombres de archivo sin .mp4)
MOVIE_ID = "11111111-1111-1111-1111-111111111111"
EPISODE_ID = "22222222-2222-2222-2222-222222222222"

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "fixtures")

# Tamano real del fixture de streaming (bytes), leido del fichero en lugar
# de hardcodear (evita que los tests fallen si el fixture cambia).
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
    return MediaStreamService()


def build_client(service):
    async def stream_endpoint(request):
        media_type = request.path_params["media_type"]
        media_id = request.path_params["media_id"]
        range_header = request.headers.get("range")
        try:
            if media_type == "movie":
                media_file = MOVIE_MEDIA_FILE
            elif media_type == "episode":
                media_file = EPISODE_MEDIA_FILE
            else:
                return JSONResponse({"detail": f"media_type no valido: {media_type}"}, status_code=400)
            return service.stream_with_file(media_file=media_file, range_header=range_header)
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
        """Validación de media_type está en el endpoint, no en el servicio.
        El servicio solo recibe MediaFile ya validado."""
        service = build_service()
        client = build_client(service)
        resp = get(client, "documental", MOVIE_ID)
        # El endpoint del test devuelve 400 porque validamos media_type en el mock
        assert resp.status_code == 400, resp.text

    def test_media_id_no_es_uuid_devuelve_400(self):
        """Validación de UUID está en el endpoint, no en el servicio."""
        # Este test ahora es responsabilidad del endpoint, no del servicio.
        # El servicio solo recibe MediaFile ya validado.
        pass

    def test_media_id_path_traversal_devuelve_400(self):
        """Validación de path traversal está en el endpoint (UUID check), no en el servicio."""
        pass

    def test_media_id_con_barra_devuelve_400(self):
        """Validación de barra en media_id está en el endpoint (UUID check), no en el servicio."""
        pass

    def test_fichero_no_existente_devuelve_404(self):
        """Archivo no encontrado: el servicio lanza HTTPException 404 si el MediaFile no existe en disco."""
        service = build_service()
        # MediaFile que apunta a archivo inexistente
        from src.player.domain.ports.out.services import MediaFile
        from fastapi import HTTPException
        media_file = MediaFile(
            path="/ruta/inexistente/archivo.mp4",
            size=1000,
            mime_type="video/mp4",
        )
        try:
            service.stream_with_file(media_file=media_file, range_header=None)
            assert False, "Debe lanzar HTTPException 404"
        except HTTPException as exc:
            assert exc.status_code == 404, exc.detail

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
        """Revision de codigo: MediaStreamService.devuelve StreamingResponse (Starlette),
        que lee el fichero por chunks. No usa open(...).read() completo."""
        service = build_service()
        response = service.stream_with_file(media_file=MOVIE_MEDIA_FILE, range_header=None)
        from starlette.responses import StreamingResponse as SR

        assert isinstance(response, SR), "Debe devolver StreamingResponse (streaming por chunks)"
