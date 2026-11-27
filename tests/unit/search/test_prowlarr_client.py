"""Tests unitarios para ProwlarrIndexerAdapter (TDD)."""
from unittest.mock import patch

import httpx
import pytest

from src.search.domain.models import SearchResult
from src.search.domain.ports.out import IIndexerService


class TestProwlarrIndexerAdapter:
    def test_implements_port(self):
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        assert issubclass(ProwlarrIndexerAdapter, IIndexerService)

    def test_search_returns_mapped_list(self):
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.status_code = 200
            mock_response.raise_for_status.return_value = None
            mock_response.json.return_value = {
                "results": [
                    {
                        "guid": "magnet:?xt=urn:btih:abc",
                        "title": "Inception 1080p",
                        "indexer": "ThePirateBay",
                        "size": 1500000000,
                        "seeders": 42,
                        "leechers": 3,
                        "magnetUrl": "magnet:?xt=urn:btih:abc",
                        "downloadUrl": "http://prowlarr/download/1.torrent",
                        "publishDate": "2024-01-15",
                        "categories": [{"name": "Movies"}],
                    }
                ]
            }
            adapter = ProwlarrIndexerAdapter(api_key="test-key")
            results = adapter.search("inception", limit=10)
            assert len(results) == 1
            item = results[0]
            assert isinstance(item, SearchResult)
            assert item.guid == "magnet:?xt=urn:btih:abc"
            assert item.title == "Inception 1080p"
            assert item.source == "prowlarr"

    def test_search_empty_query(self):
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
            adapter = ProwlarrIndexerAdapter(api_key="test-key")
            assert adapter.search("") == []

    def test_health_true(self):
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.get.return_value.status_code = 200
            adapter = ProwlarrIndexerAdapter(api_key="test-key")
            assert adapter.health() is True

    def test_health_false(self):
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.get.return_value.status_code = 500
            adapter = ProwlarrIndexerAdapter(api_key="test-key")
            assert adapter.health() is False

    def test_search_without_api_key_raises_value_error(self):
        import src.search.adapters.outgoing.prowlarr_client as prowlarr_mod
        original_key = prowlarr_mod.PROWLARR_API_KEY
        prowlarr_mod.PROWLARR_API_KEY = ""
        try:
            with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
                from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
                adapter = ProwlarrIndexerAdapter(api_key=None)
                with pytest.raises(ValueError):
                    adapter.search("inception")
        finally:
            prowlarr_mod.PROWLARR_API_KEY = original_key

    def test_search_error_raises_indexer_unavailable(self):
        """Un fallo del indexador debe propagarse, no disfrazarse de cero resultados."""
        from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter
        from src.search.domain.errors import IndexerUnavailableError

        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_client.get.side_effect = httpx.RequestError("caida")
            adapter = ProwlarrIndexerAdapter(api_key="test-key")
            with pytest.raises(IndexerUnavailableError):
                adapter.search("inception")

    def test_constructor_usa_config_defaults(self):
        """Si no se pasan args, usa valores de src.shared.config."""
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_httpx, \
             patch("src.search.adapters.outgoing.prowlarr_client.PROWLARR_URL", "http://torrent-prowlarr:9696"), \
             patch("src.search.adapters.outgoing.prowlarr_client.PROWLARR_API_KEY", "secret-from-config"):
            mock_client = mock_httpx.return_value
            from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter

            adapter = ProwlarrIndexerAdapter()

            assert adapter._base_url == "http://torrent-prowlarr:9696"
            assert adapter._api_key == "secret-from-config"

    def test_constructor_prioriza_args_sobre_config(self):
        """Args explícitos tienen prioridad sobre config."""
        with patch("src.search.adapters.outgoing.prowlarr_client.httpx.Client") as mock_httpx, \
             patch("src.search.adapters.outgoing.prowlarr_client.PROWLARR_URL", "http://config-url:9696"), \
             patch("src.search.adapters.outgoing.prowlarr_client.PROWLARR_API_KEY", "config-key"):
            mock_client = mock_httpx.return_value
            from src.search.adapters.outgoing.prowlarr_client import ProwlarrIndexerAdapter

            adapter = ProwlarrIndexerAdapter(
                base_url="http://explicit:9696",
                api_key="explicit-key",
            )

            assert adapter._base_url == "http://explicit:9696"
            assert adapter._api_key == "explicit-key"
