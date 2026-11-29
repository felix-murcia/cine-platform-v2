"""Tests unitarios para JackettIndexerAdapter (TDD: Red -> Green)."""
from typing import Dict, List
from unittest.mock import patch

import httpx
import pytest

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class TestJackettIndexerAdapter:
    """Tests para el adaptador saliente de Jackett."""

    def test_implements_port(self):
        """JackettIndexerAdapter implementa IIndexerService."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        assert issubclass(JackettIndexerAdapter, IIndexerService)

    def test_search_returns_mapped_list(self):
        """search mapea Results de Jackett a lista de SearchResult."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.status_code = 200
            mock_response.raise_for_status.return_value = None
            mock_response.json.return_value = {
                "Results": [
                    {
                        "Guid": "magnet:?xt=urn:btih:abc123",
                        "Title": "Inception 1080p",
                        "Tracker": "ThePirateBay",
                        "Size": 1500000000,
                        "Seeders": 42,
                        "Peers": 52,
                        "Leechers": 3,
                        "MagnetUri": "magnet:?xt=urn:btih:abc123",
                        "DownloadUri": "http://jackett/download/1.torrent",
                        "PublishDate": "2024-01-15",
                        "Category": 101,
                    }
                ]
            }

            adapter = JackettIndexerAdapter(api_key="test-key")
            results = adapter.search("inception", limit=10)

            assert len(results) == 1
            item = results[0]
            assert isinstance(item, SearchResult)
            assert item.guid == "magnet:?xt=urn:btih:abc123"
            assert item.title == "Inception 1080p"
            assert item.indexer == "ThePirateBay"
            assert item.size == 1500000000
            assert item.seeders == 42
            assert item.leechers == 10
            assert item.magnet_url == "magnet:?xt=urn:btih:abc123"
            assert item.torrent_url == "http://jackett/download/1.torrent"
            assert item.publish_date == "2024-01-15"
            assert item.categories == ["101"]
            assert item.source == "jackett"

            mock_client.get.assert_called_once()
            args, kwargs = mock_client.get.call_args
            assert args[0] == "/api/v2.0/indexers/all/results"
            assert kwargs["params"]["t"] == "search"
            assert kwargs["params"]["q"] == "inception"
            assert kwargs["params"]["limit"] == 10

    def test_search_empty_query_returns_empty_without_request(self):
        """query vacia -> [] sin consultar a Jackett."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value

            adapter = JackettIndexerAdapter(api_key="test-key")
            assert adapter.search("") == []
            assert adapter.search("   ") == []
            mock_client.get.assert_not_called()

    def test_health_true(self):
        """health devuelve True cuando Jackett responde 200."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.status_code = 200

            adapter = JackettIndexerAdapter(api_key="test-key")
            assert adapter.health() is True

            mock_client.get.assert_called_once_with("/")

    def test_health_false(self):
        """health devuelve False cuando Jackett no responde 200."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.status_code = 500

            adapter = JackettIndexerAdapter(api_key="test-key")
            assert adapter.health() is False

    def test_search_without_api_key_raises_value_error(self):
        """sin api_key, search lanza ValueError."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client"):
            adapter = JackettIndexerAdapter(api_key=None)
            with pytest.raises(ValueError):
                adapter.search("inception")

    def test_search_error_raises_indexer_unavailable(self):
        """Un fallo del indexador debe propagarse, no disfrazarse de cero resultados."""
        from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter
        from src.search.domain.errors import IndexerUnavailableError

        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.get.side_effect = httpx.RequestError("caida")

            adapter = JackettIndexerAdapter(api_key="test-key")
            with pytest.raises(IndexerUnavailableError):
                adapter.search("inception")

    def test_constructor_usa_config_defaults(self):
        """Si no se pasan args, usa valores de src.shared.config (solo URL)."""
        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_httpx, \
             patch("src.search.adapters.outgoing.jackett_client.JACKETT_URL", "http://torrent-jackett:9117"):
            mock_client = mock_httpx.return_value
            from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

            adapter = JackettIndexerAdapter(api_key="test-key")

            assert adapter._base_url == "http://torrent-jackett:9117"
            assert adapter._api_key == "test-key"

    def test_constructor_prioriza_args_sobre_config(self):
        """Args explícitos tienen prioridad sobre config."""
        with patch("src.search.adapters.outgoing.jackett_client.httpx.Client") as mock_httpx, \
             patch("src.search.adapters.outgoing.jackett_client.JACKETT_URL", "http://config-url:9117"):
            mock_client = mock_httpx.return_value
            from src.search.adapters.outgoing.jackett_client import JackettIndexerAdapter

            adapter = JackettIndexerAdapter(
                base_url="http://explicit:9117",
                api_key="explicit-key",
            )

            assert adapter._base_url == "http://explicit:9117"
            assert adapter._api_key == "explicit-key"
