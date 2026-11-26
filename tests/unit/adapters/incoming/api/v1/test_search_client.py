"""Test de TestClient para el router de búsqueda (search.py)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from adapters.incoming.api.v1.search import router as search_router
from adapters.incoming.api.v1.deps import get_uow
import pytest

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _build_app():
    app = FastAPI()
    app.include_router(search_router)
    return app


def test_search_content_sin_torrents():
    app = _build_app()
    mock_uow = Mock()
    mock_uow.movies.search_paginated.return_value = ([], 0)
    mock_uow.series.search_paginated.return_value = ([], 0)
    app.dependency_overrides[get_uow] = lambda: mock_uow

    client = TestClient(app)
    resp = client.get("/search?q=matrix&limit=10")
    assert resp.status_code == 200
    assert resp.json() == []


def test_search_content_con_resultados():
    app = _build_app()
    mock_movie = Mock()
    mock_movie.id = "1"
    mock_movie.title = "Matrix"
    mock_movie.year = 1999
    mock_movie.thumbnail = None
    mock_movie.duration = None
    mock_movie.size = None
    mock_movie.genre = None
    mock_movie.director = None
    mock_movie.imdb_rating = None

    mock_uow = Mock()
    mock_uow.movies.search_paginated.return_value = ([mock_movie], 1)
    mock_uow.series.search_paginated.return_value = ([], 0)
    app.dependency_overrides[get_uow] = lambda: mock_uow

    client = TestClient(app)
    resp = client.get("/search?q=matrix")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["type"] == "movie"
    assert data[0]["title"] == "Matrix"


def test_search_health():
    app = _build_app()
    mock_uow = Mock()
    app.dependency_overrides[get_uow] = lambda: mock_uow

    with patch(
        "adapters.incoming.api.v1.deps.prowlarr_indexer"
    ) as mock_prowlarr, patch(
        "adapters.incoming.api.v1.deps.jackett_indexer"
    ) as mock_jackett:
        mock_p_indexer = Mock()
        mock_p_indexer.health.return_value = True
        mock_prowlarr.return_value = mock_p_indexer
        mock_j_indexer = Mock()
        mock_j_indexer.health.return_value = False
        mock_jackett.return_value = mock_j_indexer

        client = TestClient(app)
        resp = client.get("/search/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["catalog"] is True
        assert data["prowlarr"] is True
        assert data["jackett"] is False


def test_search_content_con_torrents(monkeypatch):
    app = _build_app()
    mock_uow = Mock()
    mock_uow.movies.search_paginated.return_value = ([], 0)
    mock_uow.series.search_paginated.return_value = ([], 0)
    app.dependency_overrides[get_uow] = lambda: mock_uow

    mock_torrent = Mock()
    mock_torrent.to_dict.return_value = {
        "guid": "g1",
        "title": "Torrent X",
        "indexer": "jackett",
        "size": 100,
        "seeders": 10,
        "leechers": 2,
        "magnet_url": "magnet:...",
        "torrent_url": None,
        "publish_date": None,
        "categories": [],
        "source": "jackett",
    }

    mock_indexer = Mock()
    mock_indexer.return_value.search.return_value = [mock_torrent]

    with patch(
        "adapters.incoming.api.v1.deps.prowlarr_indexer", mock_indexer
    ):
        client = TestClient(app)
        resp = client.get("/search?q=matrix&include_torrents=true")
        assert resp.status_code == 200
        data = resp.json()
        assert any(d["type"] == "torrent" for d in data)


def test_search_torrents_sin_indexadores_devuelve_503():
    """Si todos los indexadores fallan, el cliente debe ver un error, no 0 resultados."""
    from src.search.domain.errors import IndexerUnavailableError

    app = _build_app()
    caido = Mock()
    caido.search.side_effect = IndexerUnavailableError("prowlarr", "HTTP 400")

    with patch(
        "adapters.incoming.api.v1.search.prowlarr_indexer", return_value=caido
    ), patch(
        "adapters.incoming.api.v1.search.jackett_indexer", return_value=caido
    ):
        client = TestClient(app, raise_server_exceptions=False)
        resp = client.post("/search/torrents", json={"query": "matrix", "limit": 5})

    assert resp.status_code == 503
    assert "prowlarr" in resp.json()["detail"]
