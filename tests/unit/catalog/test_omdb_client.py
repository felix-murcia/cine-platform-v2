"""Tests unitarios para OMDBMetadataAdapter."""
from typing import Dict, Optional
from unittest.mock import patch

import httpx
import pytest

from src.catalog.domain.ports.out.services import IMetadataProvider


class TestOMDBMetadataAdapter:
    """Tests para el adaptador saliente OMDB."""

    def test_implements_port(self):
        """OMDBMetadataAdapter implementa IMetadataProvider."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        assert issubclass(OMDBMetadataAdapter, IMetadataProvider)

    def test_fetch_metadata_by_title_returns_dict(self):
        """fetch_metadata por título devuelve el dict completo de OMDB."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        expected: Dict = {
            "Title": "Inception",
            "Year": "2010",
            "imdbID": "tt1375666",
            "Response": "True",
        }

        with patch("src.catalog.adapters.outgoing.omdb_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.json.return_value = expected
            mock_response.raise_for_status.return_value = None

            adapter = OMDBMetadataAdapter(api_key="test-key", language="en")
            result = adapter.fetch_metadata("Inception")

            assert result == expected
            mock_client.get.assert_called_once()
            call_args = mock_client.get.call_args
            params = call_args.kwargs["params"]
            assert params["t"] == "Inception"
            assert params["type"] == "movie"
            assert params["plot"] == "full"
            assert params["r"] == "json"
            assert params["lang"] == "en"
            assert params["apikey"] == "test-key"

    def test_fetch_metadata_by_imdb_id_returns_dict(self):
        """fetch_metadata por imdb_id devuelve el dict completo de OMDB."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        expected: Dict = {
            "Title": "Inception",
            "Year": "2010",
            "imdbID": "tt1375666",
            "Response": "True",
        }

        with patch("src.catalog.adapters.outgoing.omdb_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.json.return_value = expected
            mock_response.raise_for_status.return_value = None

            adapter = OMDBMetadataAdapter(api_key="test-key", language="en")
            result = adapter.fetch_metadata("", imdb_id="tt1375666")

            assert result == expected
            call_args = mock_client.get.call_args
            params = call_args.kwargs["params"]
            assert params["i"] == "tt1375666"
            assert params["apikey"] == "test-key"
            assert "t" not in params

    def test_fetch_metadata_response_false_returns_none(self):
        """Response False -> None."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        with patch("src.catalog.adapters.outgoing.omdb_client.httpx.Client") as mock_client_cls:
            mock_client = mock_client_cls.return_value
            mock_response = mock_client.get.return_value
            mock_response.json.return_value = {
                "Response": "False",
                "Error": "Movie not found!",
            }
            mock_response.raise_for_status.return_value = None

            adapter = OMDBMetadataAdapter(api_key="test-key", language="en")
            result = adapter.fetch_metadata("NoExiste")

            assert result is None

    def test_fetch_metadata_without_api_key_returns_none(self):
        """Sin api_key -> None."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        adapter = OMDBMetadataAdapter(api_key=None, language="en")
        result = adapter.fetch_metadata("Inception")

        assert result is None

    def test_is_available_true_with_key(self):
        """is_available devuelve True cuando hay api_key."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        adapter = OMDBMetadataAdapter(api_key="test-key", language="en")
        assert adapter.is_available() is True

    def test_is_available_false_without_key(self):
        """is_available devuelve False sin api_key."""
        from src.catalog.adapters.outgoing.omdb_client import OMDBMetadataAdapter

        adapter = OMDBMetadataAdapter(api_key=None, language="en")
        assert adapter.is_available() is False


