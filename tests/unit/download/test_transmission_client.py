"""Tests unitarios del adaptador de salida Transmission (TDD).

httpx mockeado. Valida el contrato de TransmissionClientAdapter sin infraestructura real.
"""
from unittest.mock import MagicMock, patch

import base64
import pytest

from src.download.domain.models import Torrent


def _make_response(status_code: int = 200, json_data: dict | None = None, headers: dict | None = None) -> MagicMock:
    response = MagicMock()
    response.status_code = status_code
    response.headers = headers or {}
    response.json.return_value = json_data or {"result": "success", "arguments": {}}
    response.raise_for_status = MagicMock()
    return response


def _make_httpx_response(
    status_code: int = 200,
    content: bytes = b"",
    headers: dict | None = None,
    url: str = "http://example.com/",
) -> MagicMock:
    """Respuesta HTTP saliente (para httpx.get mockeado)."""
    response = MagicMock()
    response.status_code = status_code
    response.headers = headers or {}
    response.content = content
    response.url = url
    response.raise_for_status = MagicMock()
    return response


class TestTransmissionClientAdapter:
    """Tests para TransmissionClientAdapter con httpx mockeado."""

    @pytest.fixture
    def adapter(self) -> tuple:
        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.Client"
        ) as mock_httpx:
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from src.download.adapters.outgoing.transmission_client import (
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
        assert t.status == "downloading"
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

    @pytest.mark.parametrize(
        "status_int, status_esperado",
        [
            (0, "stopped"),
            (1, "check_wait"),
            (2, "checking"),
            (3, "download_wait"),
            (4, "downloading"),
            (5, "seed_wait"),
            (6, "seeding"),
        ],
    )
    def test_get_torrents_mapea_status_enteros_a_strings(
        self, adapter: tuple, status_int: int, status_esperado: str
    ):
        """Transmission devuelve status como entero; el adaptador debe
        traducirlo a string consistente para el dominio y el frontend."""
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrents": [
                        {
                            "id": 1,
                            "name": "t",
                            "hashString": "h",
                            "status": status_int,
                            "progress": 0.5,
                            "sizeWhenDone": 100,
                            "downloadedEver": 50,
                            "uploadRatio": 1.0,
                            "rateUpload": 0,
                            "rateDownload": 0,
                            "eta": 0,
                            "addedDate": 1000,
                            "doneDate": None,
                            "magnetLink": None,
                            "files": [],
                            "labels": [],
                            "downloadDir": None,
                        }
                    ]
                },
            }
        )
        torrents = sut.get_torrents()
        assert len(torrents) == 1
        assert torrents[0].status == status_esperado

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
        from src.download.adapters.outgoing.transmission_client import TransmissionError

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
        with patch("src.download.adapters.outgoing.transmission_client.httpx.Client") as mock_httpx, \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_URL", "http://torrent-transmission:9091"), \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_PASS", "secret-from-config"), \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_USER", "transmission"):
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from src.download.adapters.outgoing.transmission_client import TransmissionClientAdapter

            sut = TransmissionClientAdapter()

            assert sut._url == "http://torrent-transmission:9091"
            assert sut._password == "secret-from-config"
            assert sut._username == "transmission"

    def test_constructor_prioriza_args_sobre_config(self):
        """Args explícitos tienen prioridad sobre config."""
        with patch("src.download.adapters.outgoing.transmission_client.httpx.Client") as mock_httpx, \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_URL", "http://config-url:9091"), \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_PASS", "config-pass"), \
             patch("src.download.adapters.outgoing.transmission_client.TRANSMISSION_USER", "config-user"):
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from src.download.adapters.outgoing.transmission_client import TransmissionClientAdapter

            sut = TransmissionClientAdapter(
                url="http://explicit:9091",
                username="explicit-user",
                password="explicit-pass",
            )

            assert sut._url == "http://explicit:9091"
            assert sut._username == "explicit-user"
            assert sut._password == "explicit-pass"


class TestAddTorrentRedirect:
    """Tests de resolución de redirección 301 y metainfo base64 (replica legacy)."""

    @pytest.fixture
    def adapter(self) -> tuple:
        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.Client"
        ) as mock_httpx:
            mock_client = MagicMock()
            mock_httpx.return_value = mock_client
            from src.download.adapters.outgoing.transmission_client import (
                TransmissionClientAdapter,
            )
            adapter_instance = TransmissionClientAdapter(url="http://transmission")
            yield adapter_instance, mock_client

    def test_magnet_prioridad_envia_filename_sin_peticion_http(self, adapter):
        """Magnet: se envía como filename directamente, sin httpx.get."""
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {"id": 1, "name": "t", "hashString": "h"}
                },
            }
        )
        magnet = "magnet:?xt=urn:btih:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"

        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.get"
        ) as mock_get:
            result = sut.add_torrent(magnet, category="Películas")

        mock_get.assert_not_called()
        payload = mock_client.post.call_args.kwargs["json"]
        assert payload["method"] == "torrent-add"
        assert payload["arguments"]["filename"] == magnet
        assert "metainfo" not in payload["arguments"]
        assert result["id"] == 1

    def test_redirect_301_a_magnet_envia_filename_final(self, adapter):
        """301 con Location a magnet: se usa el magnet final como filename."""
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {"id": 2, "name": "t", "hashString": "h"}
                },
            }
        )
        magnet_final = "magnet:?xt=urn:btih:BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB"

        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.get"
        ) as mock_get:
            mock_get.return_value = _make_httpx_response(
                status_code=301, headers={"Location": magnet_final}
            )
            sut.add_torrent("http://prowlarr/download/123", category="Películas")

        mock_get.assert_called_once()
        _, kwargs = mock_get.call_args
        assert kwargs["follow_redirects"] is False
        payload = mock_client.post.call_args.kwargs["json"]
        assert payload["arguments"]["filename"] == magnet_final
        assert "metainfo" not in payload["arguments"]

    def test_redirect_301_a_url_http_envia_metainfo_base64(self, adapter):
        """301 con Location a URL HTTP: descarga .torrent y envía metainfo base64."""
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {"id": 3, "name": "t", "hashString": "h"}
                },
            }
        )
        torrent_content = b"d8:announce12:http://tracker/13:announceee"

        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.get"
        ) as mock_get:
            mock_get.side_effect = [
                _make_httpx_response(
                    status_code=301, headers={"Location": "http://sitio.com/file.torrent"}
                ),
                _make_httpx_response(status_code=200, content=torrent_content),
            ]
            sut.add_torrent("http://prowlarr/download/123", category="Películas")

        assert mock_get.call_count == 2
        payload = mock_client.post.call_args.kwargs["json"]
        expected_metainfo = base64.b64encode(torrent_content).decode("utf-8")
        assert payload["arguments"]["metainfo"] == expected_metainfo
        assert "filename" not in payload["arguments"]

    def test_redirect_301_403_lanza_transmissionerror(self, adapter):
        """301 a URL HTTP que devuelve 403: TransmissionError con mensaje de auth."""
        sut, _ = adapter

        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.get"
        ) as mock_get:
            mock_get.side_effect = [
                _make_httpx_response(
                    status_code=301, headers={"Location": "http://sitio.com/file.torrent"}
                ),
                _make_httpx_response(status_code=403),
            ]
            from src.download.adapters.outgoing.transmission_client import TransmissionError

            with pytest.raises(TransmissionError) as exc:
                sut.add_torrent("http://prowlarr/download/123")
        assert "autenticación" in str(exc.value).lower()

    def test_url_directa_200_contenido_torrent_envia_metainfo(self, adapter):
        """URL HTTP directa con 200 y contenido .torrent: envía metainfo base64."""
        sut, mock_client = adapter
        mock_client.post.return_value = _make_response(
            json_data={
                "result": "success",
                "arguments": {
                    "torrent-added": {"id": 4, "name": "t", "hashString": "h"}
                },
            }
        )
        torrent_content = b"d10:pieces5:...."

        with patch(
            "src.download.adapters.outgoing.transmission_client.httpx.get"
        ) as mock_get:
            mock_get.return_value = _make_httpx_response(
                status_code=200, content=torrent_content
            )
            sut.add_torrent("http://sitio.com/file.torrent")

        payload = mock_client.post.call_args.kwargs["json"]
        expected_metainfo = base64.b64encode(torrent_content).decode("utf-8")
        assert payload["arguments"]["metainfo"] == expected_metainfo
