"""Puertos de salida - Repositorio de refresh tokens (Fase 8 de Sprint A)"""

from abc import ABC, abstractmethod
from datetime import datetime


class IRefreshTokenRepository(ABC):
    """Puerto para gestión de refresh tokens opacos y hasheados."""

    @abstractmethod
    def save(
        self,
        user_id: str,
        jti: str,
        family_id: str,
        expires_at,
    ) -> str:
        """Crea un refresh token y devuelve el valor plano (solo una vez)."""

    @abstractmethod
    def find_by_hash(self, token_hash: str, for_update: bool = False) -> tuple | None:
        """Busca por hash; for_update bloquea la fila.

        Retorna (user_id, jti, family_id, expires_at, revoked_at) o None.
        """

    @abstractmethod
    def session_started_at(self, token_plain: str) -> datetime | None:
        """Alta del primer token de su familia (con zona). None si no existe."""

    @abstractmethod
    def mark_revoked(self, token_hash: str) -> None:
        """Marca un refresh token como revocado (establece revoked_at)."""

    @abstractmethod
    def revoke_family(self, family_id: str) -> int:
        """Revoca todos los refresh tokens de una familia. Retorna cuántos."""

    @abstractmethod
    def revoke_by_user(self, user_id: str) -> int:
        """Revoca todos los refresh tokens de un usuario. Retorna cuántos."""

    @abstractmethod
    def rotate(self, token_plain: str, ttl_days: int) -> tuple | None:
        """Revoca el token y emite otro de su familia: (nuevo_token, user_id).

        None si no existe o caducó; si ya estaba revocado, revoca la familia.
        """
