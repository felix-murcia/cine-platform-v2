"""Puertos de envío a dispositivos."""

from abc import ABC, abstractmethod


class IDlnaRenderer(ABC):
    @abstractmethod
    def play(self, control_url: str, stream_url: str, title: str) -> None:
        """Lanza CastFailedError si el dispositivo rechaza la orden."""


class IChromecastPlayer(ABC):
    @abstractmethod
    def play(self, host: str, port: int, stream_url: str, title: str) -> bool:
        """True si la sesión quedó activa; CastFailedError si no se pudo enviar."""
