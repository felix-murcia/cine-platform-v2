"""Tests de integracion de autorizacion de stream (ADR-018, bloque B1 paso 3).

Endpoints:
- Emision:   GET /api/v1/player/stream/{media_type}/{media_id}  (cookie, get_current_user)
- Consumo:   GET /api/v1/stream/{media_type}/{media_id}?token=  (token firmado, sin cookie)

Se mocker get_current_user (emision), movie_reader (emision) y _stream_service/_token_service
modulo (consumo). Los fixtures de video estan en tests/fixtures/{movie,episode}/.
"""
import os
from datetime import datetime, timedelta, timezone
from unittest.mock import patch, MagicMock

import jwt
import pytest
from fastapi.testclient import TestClient

from src.player.adapters.outgoing.stream_token_service import StreamTokenService
from src.player.application.services.media_stream_service import MediaStreamService
from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import MediaFile
from src.shared.config import DEFAULT_SECRET_KEY, STREAM_SIGNING_KEY
from src.user.domain.models import User, UserRole
from server import app
from src.shared.adapters.local_file_system import LocalFileSystem

FIXTURES_DIR = os.path.join(os.path.dirname(__file__), "..", "fixtures")
MOVIE_ID = "11111111-1111-1111-1111-111111111111"
EPISODE_ID = "22222222-2222-2222-2222-222222222222"

# Tamano real del fixture de streaming (bytes), leido del fichero en lugar
# de hardcodear.
movie_path = os.path.join(FIXTURES_DIR, "movie", f"{MOVIE_ID}.mp4")
FILE_SIZE = os.path.getsize(movie_path)

USER = User(
    id="u1", email="a@b.c", username="usuario_a",
    role=UserRole.USER, roles=["ROLE_USER"], is_active=True,
)


class _FakeMovieReader:
    def __init__(self, movie=None):
        self._movie = movie

    def get_by_id(self, movie_id):
        return self._movie


class _FakeSerieReader:
    def __init__(self, episode=None):
        self._episode = episode

    def get_episode_by_id(self, episode_id):
        return self._episode


class _FakeProgressReader:
    def __init__(self, progress=None):
        self._progress = progress

    def get_by_user_and_media(self, user_id, media_type, media_id):
        return self._progress


class _FakeUoW:
    """UoW minimo: la emision lee la pelicula de uow.movies (R-002b)."""

    def __init__(self, movie=None, episode=None, progress=None):
        self.movies = _FakeMovieReader(movie)
        self.series = _FakeSerieReader(episode)
        self.progress = _FakeProgressReader(progress)


def _build_client():
    return TestClient(app)


def _emission_url(media_type, media_id):
    return f"/api/v1/player/stream/{media_type}/{media_id}"


def _consumption_url(media_type, media_id):
    return f"/api/v1/stream/{media_type}/{media_id}"


def _valid_stream_token(user_id="u1", media_id=MOVIE_ID, media_type="movie"):
    return StreamTokenService().sign(user_id, media_id, media_type)


def _expired_stream_token():
    now = int(datetime.now(timezone.utc).timestamp())
    payload = {
        "sub": "u1", "media_id": MOVIE_ID, "media_type": "movie",
        "iat": now - 20 * 60, "exp": now - 10 * 60,
        "iss": "cine-platform-stream", "aud": "cine-platform-stream",
    }
    return jwt.encode(payload, STREAM_SIGNING_KEY, algorithm="HS256")


def _session_token():
    """JWT de sesion (SECRET_KEY, iss=cine-platform). No sirve como token de stream."""
    from src.user.adapters.outgoing.jwt_service import JWTService

    return JWTService(secret_key=DEFAULT_SECRET_KEY).sign_token(
        {"sub": "u1", "role": "user"}
    )


class TestStreamEmission:
    """GET /api/v1/player/stream/{media_type}/{media_id} (con cookie)."""

    def test_sin_cookie_401(self):
        client = _build_client()
        resp = client.get(_emission_url("movie", MOVIE_ID))
        assert resp.status_code == 401, resp.text

    def test_con_cookie_devuelve_stream_url_y_expires_at(self):
        client = _build_client()
        movie = type("Movie", (), {"id": MOVIE_ID, "title": "Dune", "has_poster": True})()
        from src.bootstrap.deps import get_uow

        app.dependency_overrides[get_uow] = lambda: _FakeUoW(movie)
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            resp = client.get(_emission_url("movie", MOVIE_ID))
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert "stream_url" in body
        assert f"/api/v1/stream/movie/{MOVIE_ID}?token=" in body["stream_url"]
        assert "expires_at" in body
        # expires_at es ISO 8601 con zona (termina en +00:00 o Z)
        assert body["expires_at"].endswith("+00:00") or body["expires_at"].endswith("Z")
        assert body["movie_id"] == MOVIE_ID
        assert body["title"] == "Dune"

    def test_pelicula_a_medias_devuelve_la_posicion(self):
        from src.bootstrap.deps import get_uow
        from src.player.domain.models import Progress
        from src.shared.adapters.incoming.auth_deps import get_current_user

        movie = type("Movie", (), {"title": "Dune", "has_poster": False})()
        progress = Progress(position=600, duration=1000)
        app.dependency_overrides[get_uow] = lambda: _FakeUoW(movie, progress=progress)
        app.dependency_overrides[get_current_user] = lambda: USER
        try:
            resp = _build_client().get(_emission_url("movie", MOVIE_ID))
        finally:
            app.dependency_overrides.clear()

        assert resp.json()["progress"] == {
            "position": 600,
            "duration": 1000,
            "is_completed": False,
            "can_resume": True,
        }

    def test_user_id_en_query_es_400(self):
        client = _build_client()
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            resp = client.get(
                _emission_url("movie", MOVIE_ID), params={"user_id": "otro"}
            )
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 400, resp.text

    def test_media_type_invalido_400(self):
        client = _build_client()
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            resp = client.get(_emission_url("documental", MOVIE_ID))
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 400, resp.text

    def test_media_id_no_uuid_400(self):
        client = _build_client()
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            resp = client.get(_emission_url("movie", "not-a-uuid"))
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 400, resp.text

    def test_medio_inexistente_404(self):
        client = _build_client()
        inexistente = "00000000-0000-0000-0000-000000000000"
        from src.bootstrap.deps import get_uow

        app.dependency_overrides[get_uow] = lambda: _FakeUoW(None)
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            resp = client.get(_emission_url("movie", inexistente))
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 404, resp.text


class TestStreamConsumption:
    """GET /api/v1/stream/{media_type}/{media_id}?token= (sin cookie, token firmado)."""

    def setup_method(self):
        # Crear MediaFile que apunta al fixture real
        self._movie_media_file = MediaFile(
            path=movie_path,
            size=FILE_SIZE,
            mime_type="video/mp4",
        )
        # Stream service nuevo (sin argumentos en constructor)
        self._real_stream_service = MediaStreamService(files=LocalFileSystem())

    def _setup_overrides(self, media_file, is_episode=False):
        """Configura dependency_overrides para mockear UoW y media_storage."""
        from unittest.mock import MagicMock
        from src.bootstrap.deps import get_uow, media_storage

        # Mock UoW que devuelve una entidad con path que resuelve al fixture
        entity_mock = MagicMock()
        entity_mock.path = "movies/test.mp4" if not is_episode else "episodes/test.mp4"

        uow_mock = MagicMock()
        if is_episode:
            uow_mock.movies.get_by_id.return_value = None
            uow_mock.series.get_episode_by_id.return_value = entity_mock
        else:
            uow_mock.movies.get_by_id.return_value = entity_mock
            uow_mock.series.get_episode_by_id.return_value = None

        # Mock media_storage que devuelve el MediaFile real
        storage_mock = MagicMock()
        storage_mock.resolve.return_value = media_file

        # Override dependencies at app level
        def mock_get_uow():
            yield uow_mock

        app.dependency_overrides[get_uow] = mock_get_uow
        app.dependency_overrides[media_storage] = lambda: storage_mock

    def _cleanup_overrides(self):
        app.dependency_overrides.clear()

    def test_sin_token_401(self):
        client = _build_client()
        with patch(
            "src.player.adapters.incoming.stream._stream_service",
            new=self._real_stream_service,
        ):
            resp = client.get(_consumption_url("movie", MOVIE_ID))
        assert resp.status_code == 401, resp.text

    def test_cookie_valida_sin_token_es_401(self):
        """La cookie de sesion NO autoriza el consumo del stream."""
        client = _build_client()
        app.dependency_overrides[
            __import__("src.shared.adapters.incoming.auth_deps", fromlist=["get_current_user"]).get_current_user
        ] = lambda: USER
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(_consumption_url("movie", MOVIE_ID))
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 401, resp.text

    def test_token_valido_sin_range_200(self):
        client = _build_client()
        token = _valid_stream_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 200, resp.text
        assert resp.headers.get("accept-ranges") == "bytes"
        assert resp.headers.get("content-length") == str(FILE_SIZE)
        assert len(resp.content) == FILE_SIZE

    def test_token_valido_con_range_206(self):
        client = _build_client()
        token = _valid_stream_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID),
                    params={"token": token},
                    headers={"Range": "bytes=0-0"},
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 206, resp.text
        assert resp.headers.get("content-range") == f"bytes 0-0/{FILE_SIZE}"
        assert resp.headers.get("content-length") == "1"
        assert len(resp.content) == 1

    def test_token_caducado_401(self):
        client = _build_client()
        token = _expired_stream_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 401, resp.text

    def test_token_con_iss_de_sesion_401(self):
        """Token de sesion (iss=cine-platform) no autoriza consumo de stream."""
        client = _build_client()
        token = _session_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 401, resp.text

    def test_token_de_otro_media_id_403(self):
        client = _build_client()
        token = _valid_stream_token(media_id="otro-media-id")
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 403, resp.text

    def test_token_de_otro_media_type_403(self):
        client = _build_client()
        token = _valid_stream_token(media_type="episode")
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 403, resp.text

    def test_media_type_invalido_400(self):
        client = _build_client()
        token = _valid_stream_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("documental", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 400, resp.text

    def test_media_id_no_uuid_400(self):
        client = _build_client()
        token = _valid_stream_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", "not-a-uuid"), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 400, resp.text

    def test_fichero_inexistente_404(self):
        client = _build_client()
        token = _valid_stream_token(media_id="00000000-0000-0000-0000-000000000000")
        # Mock que devuelve None (archivo no encontrado en storage)
        from unittest.mock import MagicMock
        from src.bootstrap.deps import get_uow, media_storage

        entity_mock = MagicMock()
        entity_mock.path = "movies/test.mp4"

        uow_mock = MagicMock()
        uow_mock.movies.get_by_id.return_value = entity_mock
        uow_mock.series.get_episode_by_id.return_value = None

        storage_mock = MagicMock()
        storage_mock.resolve.return_value = None  # Archivo no encontrado

        def mock_get_uow():
            yield uow_mock

        app.dependency_overrides[get_uow] = mock_get_uow
        app.dependency_overrides[media_storage] = lambda: storage_mock

        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", "00000000-0000-0000-0000-000000000000"),
                    params={"token": token},
                )
        finally:
            app.dependency_overrides.clear()
        assert resp.status_code == 404, resp.text

    def test_episode_con_token_valido_200(self):
        client = _build_client()
        token = _valid_stream_token(media_id=EPISODE_ID, media_type="episode")
        episode_path = os.path.join(FIXTURES_DIR, "episode", f"{EPISODE_ID}.mp4")
        episode_media_file = MediaFile(
            path=episode_path,
            size=os.path.getsize(episode_path),
            mime_type="video/mp4",
        )
        self._setup_overrides(episode_media_file, is_episode=True)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("episode", EPISODE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 200, resp.text


class TestStreamCross:
    """Cruzados: token de stream no sirve para sesion y viceversa."""

    def setup_method(self):
        self._movie_media_file = MediaFile(
            path=movie_path,
            size=FILE_SIZE,
            mime_type="video/mp4",
        )
        self._real_stream_service = MediaStreamService(files=LocalFileSystem())

    def _setup_overrides(self, media_file):
        from unittest.mock import MagicMock
        from src.bootstrap.deps import get_uow, media_storage

        entity_mock = MagicMock()
        entity_mock.path = "movies/test.mp4"

        uow_mock = MagicMock()
        uow_mock.movies.get_by_id.return_value = entity_mock
        uow_mock.series.get_episode_by_id.return_value = None

        storage_mock = MagicMock()
        storage_mock.resolve.return_value = media_file

        def mock_get_uow():
            yield uow_mock

        app.dependency_overrides[get_uow] = mock_get_uow
        app.dependency_overrides[media_storage] = lambda: storage_mock

    def _cleanup_overrides(self):
        app.dependency_overrides.clear()

    def test_token_de_stream_en_auth_me_es_401(self):
        client = _build_client()
        token = _valid_stream_token()
        resp = client.get(
            "/api/v1/users/auth/me", headers={"Authorization": f"Bearer {token}"}
        )
        assert resp.status_code == 401, resp.text

    def test_token_de_sesion_en_stream_es_401(self):
        client = _build_client()
        token = _session_token()
        self._setup_overrides(self._movie_media_file)
        try:
            with patch(
                "src.player.adapters.incoming.stream._stream_service",
                new=self._real_stream_service,
            ):
                resp = client.get(
                    _consumption_url("movie", MOVIE_ID), params={"token": token}
                )
        finally:
            self._cleanup_overrides()
        assert resp.status_code == 401, resp.text
