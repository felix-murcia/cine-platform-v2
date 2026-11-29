"""Tests E2E para POST /api/v1/search/torrents (busqueda paralela Prowlarr + Jackett)."""
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.usefixtures("sesion_admin")


@pytest.fixture
def torrents_client():
    """TestClient con prowlarr_indexer y jackett_indexer mockeados en search.py"""
    from unittest.mock import patch, MagicMock
    from src.search.domain.models import SearchResult

    mock_prowlarr = MagicMock()
    mock_search_result = MagicMock(spec=SearchResult)
    mock_search_result.seeders = 42
    mock_search_result.leechers = 3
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
    mock_jackett_search_result.seeders = 30
    mock_jackett_search_result.leechers = 2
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

    with patch("src.search.adapters.incoming.search.prowlarr_indexer", return_value=mock_prowlarr):
        with patch("src.search.adapters.incoming.search.jackett_indexer", return_value=mock_jackett):
            from server import app
            yield TestClient(app), mock_prowlarr, mock_jackett


def test_post_search_torrents_llama_a_ambos_indexadores(torrents_client):
    client, mock_prowlarr, mock_jackett = torrents_client
    resp = client.post("/api/v1/search/torrents", json={"query": "inception", "limit": 10})
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 2
    mock_prowlarr.search.assert_called_once_with(query="inception", limit=10)
    mock_jackett.search.assert_called_once_with(query="inception", limit=10)


def test_post_search_torrents_ordena_por_seeders_desc(torrents_client):
    client, _, _ = torrents_client
    resp = client.post("/api/v1/search/torrents", json={"query": "inception", "limit": 10})
    assert resp.status_code == 200
    data = resp.json()
    assert data[0]["seeders"] >= data[1]["seeders"]
    assert data[0]["indexer"] == "prowlarr"  # 42 seeders > 30
    assert data[1]["indexer"] == "jackett"


def test_post_search_torrents_query_vacio_retorna_400(torrents_client):
    client, _, _ = torrents_client
    resp = client.post("/api/v1/search/torrents", json={"query": "  ", "limit": 10})
    assert resp.status_code == 400
    assert "detail" in resp.json()


def test_post_search_torrents_query_vacio_retorna_422(torrents_client):
    client, _, _ = torrents_client
    resp = client.post("/api/v1/search/torrents", json={"query": "", "limit": 10})
    assert resp.status_code == 422
