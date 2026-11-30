"""Detener la reproducción en un dispositivo (hallazgo 106)."""

from unittest.mock import MagicMock, Mock, patch

import pytest
from src.player.adapters.outgoing.cast import dlna
from src.player.adapters.outgoing.cast.chromecast import ChromecastPlayer
from src.player.application.use_cases.casting import (
    DeviceRegistry,
    StopChromecastUseCase,
    StopDlnaUseCase,
)
from src.player.domain.exceptions import CastFailedError, DeviceNotDiscoveredError

URL = "http://192.168.1.20/AVTransport"
HOST = "192.168.1.30"


def _registry(device):
    registry = DeviceRegistry(lambda: [device])
    registry.list()
    return registry


def test_detiene_el_televisor_descubierto():
    renderer = Mock()
    use_case = StopDlnaUseCase(_registry({"av_control_url": URL}), renderer)

    use_case.execute(URL)

    renderer.stop.assert_called_once_with(URL)
    with pytest.raises(DeviceNotDiscoveredError):
        use_case.execute("http://192.168.1.99/AVTransport")


def test_detiene_el_chromecast_descubierto():
    player = Mock()
    use_case = StopChromecastUseCase(_registry({"host": HOST, "port": 8009}), player)

    use_case.execute(HOST, 8009)

    player.stop.assert_called_once_with(HOST, 8009)
    with pytest.raises(DeviceNotDiscoveredError):
        use_case.execute(HOST, 22)


def test_el_chromecast_cierra_la_aplicacion_receptora():
    cc = MagicMock()
    with patch("pychromecast.get_chromecast_from_host", return_value=cc):
        ChromecastPlayer().stop(HOST, 8009)

    cc.quit_app.assert_called_once_with()
    cc.disconnect.assert_called_once()


def test_un_chromecast_que_falla_es_error_de_dominio():
    with patch("pychromecast.get_chromecast_from_host", side_effect=OSError("red")):
        with pytest.raises(CastFailedError):
            ChromecastPlayer().stop(HOST, 8009)


def test_dlna_envia_stop(monkeypatch):
    post = Mock(return_value=True)
    monkeypatch.setattr(dlna, "_av_post", post)

    dlna.DlnaRenderer().stop(URL)

    post.assert_called_once_with(URL, "Stop", "<InstanceID>0</InstanceID>")
    post.return_value = False
    with pytest.raises(CastFailedError):
        dlna.DlnaRenderer().stop(URL)
