"""Chromecast: descubrimiento mDNS y envío (pychromecast + zeroconf perezosos)."""

import logging
import time
from collections.abc import Callable

from src.player.domain.exceptions import CastFailedError
from src.player.domain.ports.out.services.cast import IChromecastPlayer

logger = logging.getLogger(__name__)

_cast_port = 8009


def chromecast_discovery(
    configured_hosts: str, discover: Callable[[], list[dict]]
) -> Callable[[], list[dict]]:
    """Los receptores declarados sustituyen a mDNS, que no cruza la red de Docker."""
    devices = [
        {
            "name": f"Chromecast ({host})",
            "host": host,
            "port": _cast_port,
            "type": "chromecast",
        }
        for host in (item.strip() for item in configured_hosts.split(","))
        if host
    ]
    return (lambda: devices) if devices else discover


def discover_chromecasts(timeout: int = 5) -> list[dict]:
    try:
        from pychromecast.discovery import CastBrowser, SimpleCastListener
        from zeroconf import Zeroconf

        devices = {}

        class _Listener(SimpleCastListener):
            def add_cast(self, uuid, service):
                info = browser.devices.get(uuid)
                if info:
                    devices[str(uuid)] = {
                        "name": info.friendly_name,
                        "host": info.host,
                        "port": info.port,
                        "uuid": str(uuid),
                        "type": "chromecast",
                    }

            def remove_cast(self, uuid, service, cast_info):
                pass

        listener = _Listener()
        zc = Zeroconf()
        browser = CastBrowser(listener, zeroconf_instance=zc)
        browser.start_discovery()
        time.sleep(timeout)
        browser.stop_discovery()
        zc.close()
        return list(devices.values())
    except Exception as e:  # pragma: no cover - red local / deps
        logger.warning("[Chromecast] Discovery error: %s", e, exc_info=True)
        return []


class ChromecastPlayer(IChromecastPlayer):
    def play(self, host: str, port: int, stream_url: str, title: str) -> bool:
        cc = None
        try:
            import pychromecast

            cc = pychromecast.get_chromecast_from_host(
                (host, port, None, None, None), tries=1
            )
            cc.wait(timeout=10)
            mc = cc.media_controller
            mc.play_media(stream_url, "video/mp4", title=title)
            active = mc.session_active_event.wait(timeout=15)
            logger.info(
                "[Chromecast] Enviado a %s:%s session_active=%s", host, port, active
            )
            return active
        except Exception as e:  # pragma: no cover - red local / deps
            logger.error("[Chromecast] Play error: %s", e)
            raise CastFailedError("No se pudo reproducir en el Chromecast") from e
        finally:
            # Cada conexión mantiene un hilo; la reproducción sigue en la TV.
            if cc is not None:
                cc.disconnect(timeout=5)

    def stop(self, host: str, port: int) -> None:
        cc = None
        try:
            import pychromecast

            cc = pychromecast.get_chromecast_from_host(
                (host, port, None, None, None), tries=1
            )
            cc.wait(timeout=10)
            # Cierra la aplicación receptora: la TV deja de mostrar el contenido.
            cc.quit_app()
        except Exception as e:
            logger.exception("[Chromecast] Stop error")
            raise CastFailedError("No se pudo detener el Chromecast") from e
        finally:
            if cc is not None:
                cc.disconnect(timeout=5)
