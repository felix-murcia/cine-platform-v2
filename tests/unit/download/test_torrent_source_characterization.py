"""Argumentos de torrent-add según el origen indicado."""

from types import SimpleNamespace
from unittest.mock import Mock

import httpx
import pytest

from src.download.adapters.outgoing.transmission_client import (
    TransmissionClientAdapter,
    TransmissionError,
)

SITE = "http://indexer/file"
B64 = "ZGF0b3M="  # b"datos"


def _response(status=200, url=SITE, location=None, content=b"datos"):
    def raise_for_status():
        if status >= 400:
            raise RuntimeError(f"HTTP {status}")

    return SimpleNamespace(
        status_code=status,
        url=url,
        headers={} if location is None else {"Location": location},
        content=content,
        raise_for_status=raise_for_status,
    )


def _arguments(monkeypatch, source, *responses):
    monkeypatch.setattr(httpx, "get", Mock(side_effect=list(responses)))
    client = TransmissionClientAdapter(url="http://transmission")
    request = Mock(return_value={"torrent-added": {"id": 1}})
    monkeypatch.setattr(client, "_make_request", request)
    client.add_torrent(source)
    return request.call_args.args[1]


@pytest.mark.parametrize(
    ("responses", "key", "value"),
    [
        ([_response(301, location="magnet:?x")], "filename", "magnet:?x"),
        ([_response(302, location="http://s/t"), _response()], "metainfo", B64),
        ([_response(307)], "filename", SITE),
        ([_response(url="magnet:?y")], "filename", "magnet:?y"),
        ([_response()], "metainfo", B64),
        ([_response(204)], "metainfo", B64),
    ],
)
def test_origen_por_url(monkeypatch, responses, key, value):
    assert _arguments(monkeypatch, SITE, *responses)[key] == value


@pytest.mark.parametrize(
    "responses",
    [
        [_response(403)],
        [_response(301, location="http://s/t"), _response(403)],
    ],
)
def test_sitio_que_exige_autenticacion(monkeypatch, responses):
    with pytest.raises(TransmissionError, match="requiere autenticación"):
        _arguments(monkeypatch, SITE, *responses)


def test_fallo_http(monkeypatch):
    with pytest.raises(TransmissionError, match="Error al procesar URL"):
        _arguments(monkeypatch, SITE, _response(500))


def test_metainfo_directo(monkeypatch):
    assert _arguments(monkeypatch, "  abc  ")["metainfo"] == "abc"
