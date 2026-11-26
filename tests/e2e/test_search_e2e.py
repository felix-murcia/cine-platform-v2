"""Tests E2E para las rutas de búsqueda en API v1"""
import pytest
from unittest.mock import MagicMock

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def search_client(client):
    """TestClient con prowlarr_indexer y jackett_indexer mockeados en search.py"""
    from unittest.mock import patch, MagicMock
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
            with patch("adapters.incoming.api.v1.deps.prowlarr_indexer", return_value=mock_prowlarr):
                with patch("adapters.incoming.api.v1.deps.jackett_indexer", return_value=mock_jackett):
                    yield client, mock_prowlarr, mock_jackett


def test_search_con_torrents_devuelve_resultados_del_indexador(search_client):
    client, mock_prowlarr, _ = search_client
    resp = client.get("/api/v1/search?q=inception&include_torrents=true")
    assert resp.status_code == 200
    data = resp.json()
    assert [r["title"] for r in data] == ["Inception 2010"]
    assert data[0]["type"] == "torrent"
    mock_prowlarr.search.assert_called_once_with(query="inception", limit=20)


def test_search_health_informa_cada_indexador(search_client):
    client, mock_prowlarr, mock_jackett = search_client
    resp = client.get("/api/v1/search/health")
    assert resp.status_code == 200
    assert resp.json() == {"catalog": True, "prowlarr": True, "jackett": True}
    mock_prowlarr.health.assert_called_once()
    mock_jackett.health.assert_called_once()


def test_search_empty_query_returns_422(search_client):
    client, _, _ = search_client
    resp = client.get("/api/v1/search?q=&indexer=prowlarr")
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
