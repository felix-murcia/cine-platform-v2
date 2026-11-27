"""Adaptador de salida JWT - firma y verifica tokens JWT"""

import logging
from datetime import UTC, datetime, timedelta

import jwt

from src.shared.config import ACCESS_TOKEN_TTL_MINUTES, SECRET_KEY
from src.user.domain.ports.out.services import IJWTService

logger = logging.getLogger(__name__)


class JWTService(IJWTService):
    """Servicio JWT basado en PyJWT con la SECRET_KEY de la aplicación."""

    ISSUER = "cine-platform"
    AUDIENCE = "cine-platform-api"

    def __init__(
        self,
        secret_key: str = SECRET_KEY,
        algorithm: str = "HS256",
        expire_minutes: int = ACCESS_TOKEN_TTL_MINUTES,
    ):
        self._secret_key = secret_key
        self._algorithm = algorithm
        self._expire_minutes = expire_minutes

    def sign_token(self, payload: dict) -> str:
        data = dict(payload)
        data.setdefault("iss", self.ISSUER)
        data.setdefault("aud", self.AUDIENCE)
        data["exp"] = datetime.now(UTC) + timedelta(minutes=self._expire_minutes)
        data["iat"] = datetime.now(UTC)
        return jwt.encode(data, self._secret_key, algorithm=self._algorithm)

    def decode_token(self, token: str) -> dict | None:
        try:
            return jwt.decode(
                token,
                self._secret_key,
                algorithms=[self._algorithm],
                issuer=self.ISSUER,
                audience=self.AUDIENCE,
                options={"require": ["exp", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            logger.debug("Token rechazado: %s", type(exc).__name__)
            return None
