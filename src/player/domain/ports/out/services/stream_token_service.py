"""Puerto de salida - Tokens de autorización de streaming (ADR-018)."""

from abc import ABC, abstractmethod
from datetime import timedelta

from src.shared.exceptions import StreamTokenClaims

STREAM_TOKEN_LIFETIME = timedelta(minutes=10)


class IStreamTokenService(ABC):
    @abstractmethod
    def sign(self, user_id: str, media_id: str, media_type: str) -> str:
        """Firma un token corto para consumir un medio concreto."""

    @abstractmethod
    def verify(self, token: str) -> StreamTokenClaims:
        """Devuelve los claims; lanza StreamTokenError si el token no vale."""
