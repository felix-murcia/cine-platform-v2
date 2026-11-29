"""Chromecast declarado por configuración (ADR-031, hallazgo 87)."""

from unittest.mock import Mock

from src.player.adapters.outgoing.cast.chromecast import chromecast_discovery


def test_los_receptores_configurados_se_ofrecen_sin_descubrir():
    discover = Mock()

    devices = chromecast_discovery(" 192.168.1.110, ,192.168.1.111", discover)()

    assert devices == [
        {
            "name": f"Chromecast ({host})",
            "host": host,
            "port": 8009,
            "type": "chromecast",
        }
        for host in ("192.168.1.110", "192.168.1.111")
    ]
    discover.assert_not_called()


def test_sin_configuracion_se_descubren_en_la_red():
    discover = Mock(return_value=[{"host": "x"}])

    assert chromecast_discovery("", discover)() == [{"host": "x"}]
