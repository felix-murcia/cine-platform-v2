"""Hallazgo 69: solo red local y solo el stream de la propia aplicación."""

import pytest
from src.player.domain.cast_targets import ensure_local_device, ensure_own_stream
from src.player.domain.exceptions import CastTargetNotAllowedError


@pytest.mark.parametrize("host", ["192.168.1.20", "10.0.0.5", "172.16.3.4"])
def test_admite_ips_de_red_local(host):
    ensure_local_device(host)


@pytest.mark.parametrize(
    "host",
    ["127.0.0.1", "8.8.8.8", "169.254.169.254", "0.0.0.0", "postgres", "", None],
)
def test_rechaza_destinos_que_no_son_de_la_red_local(host):
    with pytest.raises(CastTargetNotAllowedError):
        ensure_local_device(host)


@pytest.mark.parametrize(
    "url",
    [
        "/api/v1/stream/movie/1?token=t",
        "http://192.168.1.10:3003/api/v1/stream/movie/1?token=t",
    ],
)
def test_admite_el_stream_propio(url):
    ensure_own_stream(url)


@pytest.mark.parametrize(
    "url",
    [
        "http://evil.example/api/v1/stream/movie/1",
        "http://127.0.0.1/api/v1/stream/movie/1",
        "http://192.168.1.10/admin",
        "/api/v1/stream/../users",
        "/api/v1/stream/%2e%2e/users",
        "file:///api/v1/stream/x",
        "//evil.example/api/v1/stream/x",
        "http://[mal/api/v1/stream/x",
    ],
)
def test_rechaza_cualquier_otra_url(url):
    with pytest.raises(CastTargetNotAllowedError):
        ensure_own_stream(url)
