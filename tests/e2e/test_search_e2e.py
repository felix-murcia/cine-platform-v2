"""Tests E2E para las rutas de búsqueda en API v1"""
import pytest
from unittest.mock import MagicMock


@pytest.fixture
def search_client():
    """TestClient con prowlarr_indexer y jackett_indexer mockeados en search.py"""
    from unittest.mock import patch, MagicMock
    from fastapi.testclient import TestClient
    from src.search.domain.models import SearchResult

    mock_prowlarr = MagicMock()
    # Crear un SearchResult mock con to_dict
    mock_search_result = MagicMock(spec=SearchResult)
    mock_search_result.to_dict.return_value = {
        "guid": "magnet:?xt=urn:btih:abc123",
        "title": "Inception 2010",
        "indexer": "prowlarr",
        "size": 1500000000,
        "seeders": 42,
        "leechers": 3,
        "magnet_url": "magnet:?xt=urn:btih:abc123",
        "torrent_url": "http://prowlarr/download/1.torrent",
        "publish_date": "2024-01-15",
        "categories": ["Movies"],
        "source": "prowlarr",
    }
    mock_prowlarr.search.return_value = [mock_search_result]
    mock_prowlarr.health.return_value = True

    mock_jackett = MagicMock()
    mock_jackett_search_result = MagicMock(spec=SearchResult)
    mock_jackett_search_result.to_dict.return_value = {
        "guid": "magnet:?xt=urn:btih:def456",
        "title": "The Matrix 1999",
        "indexer": "jackett",
        "size": 800000000,
        "seeders": 30,
        "leechers": 2,
        "magnet_url": "magnet:?xt=urn:btih:def456",
        "torrent_url": "http://jackett/download/2.torrent",
        "publish_date": "2024-01-20",
        "categories": ["Movies"],
        "source": "jackett",
    }
    mock_jackett.search.return_value = [mock_jackett_search_result]
    mock_jackett.health.return_value = True

    with patch("adapters.incoming.api.v1.search.prowlarr_indexer", return_value=mock_prowlarr):
        with patch("adapters.incoming.api.v1.search.jackett_indexer", return_value=mock_jackett):
            from server import app
            yield TestClient(app), mock_prowlarr, mock_jackett


def test_search_prowlarr_returns_mocked_results(search_client):
    client, mock_prowlarr, _ = search_client
    resp = client.get("/api/v1/search?q=inception&indexer=prowlarr")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["title"] == "Inception 2010"
    assert data[0]["indexer"] == "prowlarr"
    mock_prowlarr.search.assert_called_once_with(query="inception", limit=20)


def test_search_health_prowlarr(search_client):
    client, mock_prowlarr, _ = search_client
    resp = client.get("/api/v1/search/health?indexer=prowlarr")
    assert resp.status_code == 200
    data = resp.json()
    assert data["indexer"] == "prowlarr"
    assert data["healthy"] is True
    mock_prowlarr.health.assert_called_once()


def test_search_jackett_mocked(search_client):
    client, _, mock_jackett = search_client
    resp = client.get("/api/v1/search?q=matrix&indexer=jackett")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["title"] == "The Matrix 1999"
    assert data[0]["indexer"] == "jackett"
    mock_jackett.search.assert_called_once_with(query="matrix", limit=20)


def test_search_empty_query_returns_422(search_client):
    client, _, _ = search_client
    resp = client.get("/api/v1/search?q=&indexer=prowlarr")
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data


def test_search_health_jackett(search_client):
    client, _, mock_jackett = search_client
    resp = client.get("/api/v1/search/health?indexer=jackett")
    assert resp.status_code == 200
    data = resp.json()
    assert data["indexer"] == "jackett"
    assert data["healthy"] is True
    mock_jackett.health.assert_called_once()
