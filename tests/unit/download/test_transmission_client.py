"""Tests unitarios del adaptador de salida Transmission (TDD).

httpx mockeado. Valida el contrato de TransmissionClientAdapter sin infraestructura real.
"""
from unittest.mock import MagicMock, patch

import pytest

from src.download.domain.models import Torrent


def _make_response(status_code: int = 200, json_data: dict | None = None, headers: dict | None = None) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.headers = headers or {}
    response.json.return_value = json_data or {"result": "success", "arguments": {}}
    response.raise_for_status = MagicMock()
    return response


class TestTransmissionClientAdapter:
    """Tests para TransmissionClientAdapter con httpx mockeado."""

    @pytest.fixture
    def adapter(self) -> tuple:
        with patch(
            "adapters.outgoing.services.transmission_client.httpx.Client"
        ) as mock_httpx:
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from adapters.outgoing.services.transmission_client import (
                TransmissionClientAdapter,
            )

            sut = TransmissionClientAdapter(
                url="http://localhost:9091/transmission",
                password="test-pass",
                timeout=30,
            )
            yield sut, mock_client

    def test_add_torrent_magnet_devuelve_id(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {
                        "id": 42,
                        "name": "pelicula",
                        "hashString": "abc123def456",
                    }
                },
            }
        )
        result = sut.add_torrent("magnet:?xt=urn:btih:abc123&dn=pelicula")

        assert result["id"] == 42
        assert result["name"] == "pelicula"
        assert result["hash"] == "abc123def456"
        payload = mock_client.post.call_args.kwargs["json"]
        assert payload["method"] == "torrent-add"
        assert payload["arguments"]["filename"] == "magnet:?xt=urn:btih:abc123&dn=pelicula"
        assert payload["arguments"]["paused"] is False

    def test_add_torrent_con_categoria(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {
                        "id": 43,
                        "name": "pelicula",
                        "hashString": "h",
                        "labels": ["Acción"],
                    }
                },
            }
        )
        result = sut.add_torrent("magnet:?xt=urn:btih:x", category="Acción")

        assert result["category"] == "Acción"
        assert mock_client.post.call_args.kwargs["json"]["arguments"]["labels"] == ["Acción"]

    def test_get_torrents_mapea_lista(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrents": [
                        {
                            "id": 1,
                            "name": "Película",
                            "hashString": "hash1",
                            "status": 4,
                            "progress": 1.0,
                            "sizeWhenDone": 1000,
                            "downloadedEver": 1000,
                            "uploadRatio": 1.5,
                            "rateUpload": 100,
                            "rateDownload": 200,
                            "eta": 0,
                            "addedDate": 1000000,
                            "doneDate": 2000000,
                            "magnetLink": "magnet:?xt=hash1",
                            "files": [{"name": "f.mkv", "size": 1000}],
                            "labels": ["Acción"],
                            "downloadDir": "/descargas",
                        }
                    ]
                },
            }
        )
        torrents = sut.get_torrents()

        assert len(torrents) == 1
        t = torrents[0]
        assert isinstance(t, Torrent)
        assert t.id == 1
        assert t.name == "Película"
        assert t.hash_string == "hash1"
        assert t.status == 4
        assert t.progress == 1.0
        assert t.size_when_done == 1000
        assert t.downloaded_ever == 1000
        assert t.upload_ratio == 1.5
        assert t.rate_upload == 100
        assert t.rate_download == 200
        assert t.eta == 0
        assert t.added_date == 1000000
        assert t.done_date == 2000000
        assert t.magnet_link == "magnet:?xt=hash1"
        assert t.files == [{"name": "f.mkv", "size": 1000}]
        assert t.category == "Acción"
        assert t.download_dir == "/descargas"

    def test_get_torrent_devuelve_uno_o_none(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrents": [
                        {
                            "id": 5,
                            "name": "T",
                            "hashString": "h",
                            "status": 4,
                            "progress": 0.5,
                            "sizeWhenDone": 10,
                            "downloadedEver": 5,
                            "uploadRatio": 0.0,
                            "rateUpload": 0,
                            "rateDownload": 0,
                            "eta": 0,
                            "addedDate": 1,
                        }
                    ]
                },
            }
        )
        assert sut.get_torrent(5).id == 5

        mock_client.post.return_value = _make_response(
            json_data={"result": "success", "arguments": {"torrents": []}}
        )
        assert sut.get_torrent(99) is None

    def test_remove_torrent_devuelve_true(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response()
        assert sut.remove_torrent(7) is True
        payload = mock_client.post.call_args.kwargs["json"]
        assert payload["method"] == "torrent-remove"
        assert payload["arguments"] == {"ids": [7], "delete-local-data": False}

    def test_remove_torrent_not_found_devuelve_true(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "client-error",
                "arguments": {"message": "torrent not found"},
            }
        )
        assert sut.remove_torrent(9) is True

    def test_stop_y_start_devuelven_true(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response()
        assert sut.stop_torrent(3) is True
        assert sut.start_torrent(3) is True
        assert mock_client.post.call_args.kwargs["json"]["method"] == "torrent-start"

    def test_result_no_success_lanza_TransmissionError(self, adapter: tuple) -> None:
        from adapters.outgoing.services.transmission_client import TransmissionError

        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(json_data={"result": "client-error"})
        with pytest.raises(TransmissionError):
            sut.stop_torrent(1)

    def test_flujo_409_renueva_session_id(self, adapter: tuple) -> None:
        sut, mock_client = adapter
        resp_409 = _make_response(409, headers={"X-Transmission-Session-Id": "sess-123"})
        resp_sesion = _make_response(200, json_data={"result": "success", "arguments": {}})
        resp_add = _make_response(
            200,
            json_data={
                "result": "success",
                "arguments": {"torrent-added": {"id": 99, "name": "n", "hashString": "h"}},
            },
        )
        mock_client.post.side_effect = [resp_409, resp_sesion, resp_add]

        result = sut.add_torrent("magnet:?xt=urn:btih:xyz")

        assert result["id"] == 99
        assert sut._session_id == "sess-123"
        assert mock_client.post.call_count == 3
        ultima = mock_client.post.call_args
        assert ultima.kwargs["headers"]["X-Transmission-Session-Id"] == "sess-123"

    def test_constructor_usa_config_defaults(self):
        """Si no se pasan args, usa valores de src.shared.config."""
        with patch("adapters.outgoing.services.transmission_client.httpx.Client") as mock_httpx, \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_URL", "http://torrent-transmission:9091"), \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_PASS", "secret-from-config"), \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_USER", "transmission"):
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from adapters.outgoing.services.transmission_client import TransmissionClientAdapter

            sut = TransmissionClientAdapter()

            assert sut._url == "http://torrent-transmission:9091"
            assert sut._password == "secret-from-config"
            assert sut._username == "transmission"

    def test_constructor_prioriza_args_sobre_config(self):
        """Args explícitos tienen prioridad sobre config."""
        with patch("adapters.outgoing.services.transmission_client.httpx.Client") as mock_httpx, \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_URL", "http://config-url:9091"), \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_PASS", "config-pass"), \
             patch("adapters.outgoing.services.transmission_client.TRANSMISSION_USER", "config-user"):
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from adapters.outgoing.services.transmission_client import TransmissionClientAdapter

            sut = TransmissionClientAdapter(
                url="http://explicit:9091",
                username="explicit-user",
                password="explicit-pass",
            )

            assert sut._url == "http://explicit:9091"
            assert sut._username == "explicit-user"
            assert sut._password == "explicit-pass"
