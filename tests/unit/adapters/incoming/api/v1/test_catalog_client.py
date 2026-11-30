"""Test de TestClient para el router de catálogo (catalog.py)."""

from fastapi import FastAPI
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch

from src.catalog.adapters.incoming.catalog import router as catalog_router
from src.bootstrap.deps import get_uow
from src.shared.adapters.incoming.auth_deps import get_current_user


def _build_app():
    app = FastAPI()
    app.include_router(catalog_router)
    app.dependency_overrides[get_current_user] = lambda: Mock(id="u1")
    return app


def _mock_uow():
    uow = Mock()
    uow.movies.list_paginated.return_value = ([], 0)
    uow.movies.get.return_value = None
    uow.movies.search_paginated.return_value = ([], 0)
    uow.movies.get_recent.return_value = []
    uow.movies.filter_movies.return_value = ([], 0)
    uow.movies.list_filtered.return_value = ([], 0)
    uow.movies.get_by_id.return_value = None
    uow.series.list_paginated.return_value = ([], 0)
    uow.series.search_paginated.return_value = ([], 0)
    uow.series.list_all.return_value = []
    uow.series.get_with_episodes.return_value = None
    uow.movies.delete.return_value = True
    uow.series.delete.return_value = True
    return uow


def _mock_cache():
    cache = Mock()
    cache.get_movies_list.return_value = None
    cache.get_movies_recent.return_value = None
    cache.get_movies_by_genre.return_value = None
    cache.get_series_by_genre.return_value = None
    cache.set_movies_list = Mock()
    cache.set_movies_recent = Mock()
    cache.set_movies_by_genre = Mock()
    cache.set_series_by_genre = Mock()
    cache.invalidate_all = Mock()
    return cache


def _mock_auth_deps():
    return Mock()


def test_catalog_list_movies():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/movies?limit=10&offset=0")
        assert resp.status_code == 200


def test_catalog_list_recent_movies():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/movies/recent?limit=5")
        assert resp.status_code == 200


def test_catalog_movies_by_genre():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/movies/by-genre")
        assert resp.status_code == 200


def test_catalog_series_by_genre():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/series/by-genre")
        assert resp.status_code == 200


def test_catalog_search_movies():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/movies/search?q=matrix")
        assert resp.status_code == 200


def test_catalog_filter_movies():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/movies/filter?genre=accion")
        assert resp.status_code == 200


def test_catalog_list_series():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/series?limit=10")
        assert resp.status_code == 200


def test_catalog_search_series():
    app = _build_app()
    uow = _mock_uow()
    cache = _mock_cache()
    app.dependency_overrides[get_uow] = lambda: uow

    with patch("src.catalog.adapters.incoming.catalog.catalog_cache", return_value=cache):
        client = TestClient(app)
        resp = client.get("/catalog/series/search?q=matrix")
        assert resp.status_code == 200


def test_catalog_get_movie_not_found():
    app = _build_app()
    uow = _mock_uow()
    app.dependency_overrides[get_uow] = lambda: uow

    client = TestClient(app)
    resp = client.get("/catalog/movies/999")
    assert resp.status_code == 404


def test_catalog_get_serie_not_found():
    app = _build_app()
    uow = _mock_uow()
    app.dependency_overrides[get_uow] = lambda: uow

    client = TestClient(app)
    resp = client.get("/catalog/series/999")
    assert resp.status_code == 404
