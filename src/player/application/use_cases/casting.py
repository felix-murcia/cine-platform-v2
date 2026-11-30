"""Descubrimiento de dispositivos y envío de la reproducción."""

import logging
import threading
import time
from collections.abc import Callable
from urllib.parse import urlsplit

from src.player.domain.cast_targets import device_stream_url, ensure_local_device
from src.player.domain.exceptions import DeviceNotDiscoveredError
from src.player.domain.ports.out.services.cast import (
    IChromecastPlayer,
    IDlnaRenderer,
)

logger = logging.getLogger(__name__)


class DeviceRegistry:
    """Dispositivos descubiertos por el servidor, con caducidad."""

    def __init__(
        self,
        discover: Callable[[], list[dict]],
        ttl: float = 30,
        clock: Callable[[], float] = time.time,
    ):
        self._discover = discover
        self._ttl = ttl
        self._clock = clock
        self._lock = threading.Lock()
        self._devices: list[dict] = []
        self._discovered_at: float | None = None

    def list(self, refresh: bool = False) -> list[dict]:
        with self._lock:
            if refresh or self._expired():
                self._refresh()
            return self._devices

    def require(self, **target) -> None:
        """Impide usar el servidor para conectar a destinos elegidos por el cliente."""
        if not any(
            all(device.get(key) == value for key, value in target.items())
            for device in self._devices
        ):
            raise DeviceNotDiscoveredError("Dispositivo no descubierto")

    def _expired(self) -> bool:
        if self._discovered_at is None:
            return True
        return self._clock() - self._discovered_at > self._ttl

    def _refresh(self) -> None:
        try:
            self._devices = self._discover()
            self._discovered_at = self._clock()
            logger.info("Dispositivos encontrados: %s", len(self._devices))
        except Exception:
            logger.exception("Error al descubrir dispositivos")


class PlayOnDlnaUseCase:
    def __init__(
        self,
        devices: DeviceRegistry,
        renderer: IDlnaRenderer,
        public_base_url: str,
    ):
        self._public_base_url = public_base_url
        self._devices = devices
        self._renderer = renderer

    def execute(self, control_url: str, stream_url: str, title: str) -> None:
        self._devices.require(av_control_url=control_url)
        ensure_local_device(urlsplit(control_url).hostname)
        stream_url = device_stream_url(stream_url, self._public_base_url)
        self._renderer.play(control_url, stream_url, title)


class PlayOnChromecastUseCase:
    def __init__(
        self,
        devices: DeviceRegistry,
        player: IChromecastPlayer,
        public_base_url: str,
    ):
        self._public_base_url = public_base_url
        self._devices = devices
        self._player = player

    def execute(self, host: str, port: int, stream_url: str, title: str) -> bool:
        self._devices.require(host=host, port=port)
        ensure_local_device(host)
        stream_url = device_stream_url(stream_url, self._public_base_url)
        return self._player.play(host, port, stream_url, title)


class StopDlnaUseCase:
    def __init__(self, devices: DeviceRegistry, renderer: IDlnaRenderer):
        self._devices = devices
        self._renderer = renderer

    def execute(self, control_url: str) -> None:
        self._devices.require(av_control_url=control_url)
        ensure_local_device(urlsplit(control_url).hostname)
        self._renderer.stop(control_url)


class StopChromecastUseCase:
    def __init__(self, devices: DeviceRegistry, player: IChromecastPlayer):
        self._devices = devices
        self._player = player

    def execute(self, host: str, port: int) -> None:
        self._devices.require(host=host, port=port)
        ensure_local_device(host)
        self._player.stop(host, port)
