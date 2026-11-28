"""Adaptador de salida PostgreSQL - Repositorio de refresh tokens (Fase 8 de Sprint A)"""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import func

from src.shared.persistence.repository_base import PostgresRepository
from src.user.adapters.persistence.refresh_token_model import RefreshTokenModel
from src.user.adapters.persistence.user_model import UserModel
from src.user.domain.ports.out.repositories.refresh_token import IRefreshTokenRepository

# Margen en el que otra pestaña puede presentar un refresh recién rotado.
_REUSE_GRACE = timedelta(seconds=10)


def _hash_token(token: str) -> str:
    import hashlib

    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class PostgresRefreshTokenRepository(PostgresRepository, IRefreshTokenRepository):
    """Implementación PostgreSQL de IRefreshTokenRepository."""

    def save(
        self,
        user_id: str,
        jti: str,
        family_id: str,
        expires_at,
    ) -> str:
        """Crea un refresh token y devuelve el valor plano (solo una vez)."""
        plain = str(uuid4())
        model = RefreshTokenModel(
            user_id=user_id,
            token_hash=_hash_token(plain),
            jti=jti,
            family_id=family_id,
            expires_at=expires_at,
        )
        self._session.add(model)
        self._persist()
        return plain

    def find_by_hash(self, token_hash: str, for_update: bool = False) -> tuple | None:
        """Busca por hash. Retorna (user_id, jti, family_id, expires_at, revoked_at) o None."""
        query = self._session.query(RefreshTokenModel).filter(
            RefreshTokenModel.token_hash == token_hash
        )
        if for_update:
            query = query.with_for_update()
        model = query.first()
        if model is None:
            return None
        return (
            model.user_id,
            model.jti,
            model.family_id,
            model.expires_at,
            model.revoked_at,
        )

    def session_started_at(self, token_plain: str) -> datetime | None:
        found = self.find_by_hash(_hash_token(token_plain))
        if found is None:
            return None
        started = (
            self._session.query(func.min(RefreshTokenModel.created_at))
            .filter(RefreshTokenModel.family_id == found[2])
            .scalar()
        )
        # SQLite devuelve las fechas sin zona; se guardan en UTC.
        return started if started.tzinfo else started.replace(tzinfo=UTC)

    def mark_revoked(self, token_hash: str) -> None:
        """Marca un refresh token como revocado (establece revoked_at)."""
        model = (
            self._session.query(RefreshTokenModel)
            .filter(RefreshTokenModel.token_hash == token_hash)
            .first()
        )
        if model is not None and model.revoked_at is None:
            model.revoked_at = datetime.now(UTC)
            self._persist()

    def revoke_family(self, family_id: str) -> int:
        """Revoca todos los refresh tokens de una familia. Retorna cuántos."""
        now = datetime.now(UTC)
        count = (
            self._session.query(RefreshTokenModel)
            .filter(RefreshTokenModel.family_id == family_id)
            .filter(RefreshTokenModel.revoked_at.is_(None))
            .update({RefreshTokenModel.revoked_at: now}, synchronize_session=False)
        )
        self._persist()
        return count

    def revoke_by_user(self, user_id: str) -> int:
        """Revoca todos los refresh tokens de un usuario. Retorna cuántos."""
        now = datetime.now(UTC)
        count = (
            self._session.query(RefreshTokenModel)
            .filter(RefreshTokenModel.user_id == user_id)
            .filter(RefreshTokenModel.revoked_at.is_(None))
            .update({RefreshTokenModel.revoked_at: now}, synchronize_session=False)
        )
        self._persist()
        return count

    def rotate(self, token_plain: str, ttl_days: int) -> tuple | None:
        """Rota un refresh token.

        - Busca el token por hash.
        - Si no existe, está revocado o está expirado: devuelve None (no rota).
        - Si es válido: lo revoca, crea uno nuevo en la misma familia con el
          mismo user_id y devuelve (nuevo_valor_plano, user_id).
        - Si el token se revocó hace más de `_REUSE_GRACE` (reutilización):
          revoca toda la familia antes de devolver None.
        """
        token_hash = _hash_token(token_plain)
        # Bloqueo de fila: una rotacion simultanea espera y ve el token revocado.
        found = self.find_by_hash(token_hash, for_update=True)
        if found is None:
            return None
        user_id, _jti, family_id, expires_at, revoked_at = found

        if revoked_at is not None:
            if revoked_at.tzinfo is None:
                revoked_at = revoked_at.replace(tzinfo=UTC)
            if datetime.now(UTC) - revoked_at > _REUSE_GRACE:
                # Reutilización tardía: revoca toda la familia.
                self.revoke_family(family_id)
            return None

        if expires_at is not None and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=UTC)
        if expires_at is not None and expires_at < datetime.now(UTC):
            # Caducado.
            return None

        if self._session.get(UserModel, user_id) is None:
            # Token huérfano anterior a la FK: emitir otro la violaría.
            return None

        # Rotar: revocar el usado y crear uno nuevo en la misma familia.
        self.mark_revoked(token_hash)
        new_jti = str(uuid4())
        new_expires = datetime.now(UTC) + timedelta(days=ttl_days)
        new_plain = self.save(user_id, new_jti, family_id, new_expires)
        return (new_plain, user_id)
