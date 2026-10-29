"""Puertos de salida - Repositorio de refresh tokens (Fase 8 de Sprint A)"""
from typing import Optional, Tuple
from uuid import UUID


class IRefreshTokenRepository:
    """Puerto para gestión de refresh tokens opacos y hasheados."""

    def save(
        self,
        user_id: str,
        jti: str,
        family_id: str,
        expires_at,
    ) -> str:
        """Crea un refresh token y devuelve el valor plano (solo una vez)."""
        ...

    def find_by_token_hash(self, token_hash: str) -> Optional[Tuple[str, str, str, bool, bool]]:
        """Busca por hash.

        Retorna (user_id, jti, family_id, is_expired, is_revoked) o None.
        """
        ...

    def mark_revoked(self, token_hash: str) -> None:
        """Marca un refresh token como revocado (establece revoked_at)."""
        ...

    def revoke_family(self, family_id: str) -> int:
        """Revoca todos los refresh tokens de una familia. Retorna cuántos."""
        ...

    def revoke_by_user(self, user_id: str) -> int:
        """Revoca todos los refresh tokens de un usuario. Retorna cuántos."""
        ...
