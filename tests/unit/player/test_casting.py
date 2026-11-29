"""Envío a dispositivos de la red local (H-01, C-06)."""

from unittest.mock import Mock

import pytest
from src.player.application.use_cases.casting import (
    DeviceRegistry,
    PlayOnChromecastUseCase,
    PlayOnDlnaUseCase,
)
from src.player.domain.exceptions import CastFailedError, DeviceNotDiscoveredError

URL = "http://192.168.1.20/AVTransport"
STREAM = "/api/v1/stream/movie/1?token=t"
BASE = "http://192.168.1.10:5003"


def _registry(devices, clock=lambda: 0.0):
    discover = Mock(return_value=devices)
    return DeviceRegistry(discover, ttl=30, clock=clock), discover


def test_el_descubrimiento_se_cachea_hasta_que_caduca():
    now = [100.0]
    registry, discover = _registry([{"a": 1}], clock=lambda: now[0])

    assert registry.list() == [{"a": 1}]
    registry.list()
    assert discover.call_count == 1
    registry.list(refresh=True)
    now[0] += 31
    registry.list()
    assert discover.call_count == 3


def test_un_descubrimiento_fallido_conserva_la_lista_anterior(caplog):
    registry, discover = _registry([{"a": 1}])
    registry.list(refresh=True)
    discover.side_effect = OSError("red")

    assert registry.list(refresh=True) == [{"a": 1}]
    assert "descubr" in caplog.text.lower()


def test_destino_no_descubierto():
    registry, _ = _registry([])
    renderer = Mock()

    with pytest.raises(DeviceNotDiscoveredError):
        PlayOnDlnaUseCase(registry, renderer, BASE).execute(URL, STREAM, "t")
    renderer.play.assert_not_called()


def test_dlna_envia_al_dispositivo_descubierto():
    registry, _ = _registry([{"av_control_url": URL}])
    registry.list()
    renderer = Mock()

    PlayOnDlnaUseCase(registry, renderer, BASE).execute(URL, STREAM, "t")

    renderer.play.assert_called_once_with(URL, BASE + STREAM, "t")


def test_chromecast_exige_host_y_puerto_descubiertos():
    registry, _ = _registry([{"host": "192.168.1.30", "port": 8009}])
    registry.list()
    player = Mock()
    player.play.return_value = True
    use_case = PlayOnChromecastUseCase(registry, player, BASE)

    assert use_case.execute("192.168.1.30", 8009, STREAM, "t") is True
    with pytest.raises(DeviceNotDiscoveredError):
        use_case.execute("192.168.1.30", 22, STREAM, "t")


def test_el_error_de_reproduccion_es_de_dominio():
    assert issubclass(CastFailedError, Exception)


@pytest.mark.parametrize("base", [BASE, BASE + "/"])
def test_la_tv_recibe_la_url_completa(base):
    registry, _ = _registry(
        [{"av_control_url": URL, "host": "192.168.1.30", "port": 8009}]
    )
    registry.list()
    renderer, player = Mock(), Mock()

    PlayOnDlnaUseCase(registry, renderer, base).execute(URL, STREAM, "t")
    PlayOnChromecastUseCase(registry, player, base).execute(
        "192.168.1.30", 8009, STREAM, "t"
    )

    renderer.play.assert_called_once_with(URL, BASE + STREAM, "t")
    player.play.assert_called_once_with("192.168.1.30", 8009, BASE + STREAM, "t")


def test_sin_url_publica_no_se_envia_una_ruta_relativa():
    registry, _ = _registry([{"av_control_url": URL}])
    registry.list()
    renderer = Mock()

    with pytest.raises(CastFailedError, match="CAST_PUBLIC_BASE_URL"):
        PlayOnDlnaUseCase(registry, renderer, "").execute(URL, STREAM, "t")
    renderer.play.assert_not_called()


def test_una_url_absoluta_se_envia_tal_cual():
    registry, _ = _registry([{"av_control_url": URL}])
    registry.list()
    renderer = Mock()
    absolute = "http://192.168.1.11" + STREAM

    PlayOnDlnaUseCase(registry, renderer, BASE).execute(URL, absolute, "t")

    renderer.play.assert_called_once_with(URL, absolute, "t")
