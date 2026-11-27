"""Servicio de tokens de stream (ADR-018).

Firma y verifica JWT cortos para autorizar el consumo de streaming. Usa
STREAM_SIGNING_KEY, separada de SECRET_KEY (que firma los JWT de sesión).
No se reutiliza JWTService: el token de stream no necesita nada de la sesión
(ni get_current_user, ni refresh, ni iss/aud de sesión).

Contrato:
- sign(user_id, media_id, media_type) -> str
  Claims: sub=user_id, media_id, media_type, iat, exp (10 min),
  iss="cine-platform-stream", aud="cine-platform-stream".
- verify(token) -> StreamTokenClaims
  Lanza StreamTokenError si la firma es invalida, exp caducado, iss/aud
  incorrectos o faltan claims. Nunca devuelve None silencioso.
"""

from datetime import UTC, datetime, timedelta

import jwt

from src.player.domain.ports.out.services.stream_token_service import (
    IStreamTokenService,
)
from src.shared.config import STREAM_SIGNING_KEY
from src.shared.exceptions import StreamTokenClaims, StreamTokenError


class StreamTokenService(IStreamTokenService):
    """Servicio JWT dedicado a tokens de stream, con clave propia."""

    ISSUER = "cine-platform-stream"
    AUDIENCE = "cine-platform-stream"
    EXPIRE_MINUTES = 10
    ALGORITHM = "HS256"

    def __init__(self, secret_key: str = STREAM_SIGNING_KEY):
        if not secret_key:
            raise ValueError("STREAM_SIGNING_KEY no puede estar vacia.")
        self._secret_key = secret_key

    def sign(self, user_id: str, media_id: str, media_type: str) -> str:
        """Firma un token de stream para (user_id, media_id, media_type)."""
        now = datetime.now(UTC)
        payload: dict = {
            "sub": user_id,
            "media_id": media_id,
            "media_type": media_type,
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=self.EXPIRE_MINUTES)).timestamp()),
            "iss": self.ISSUER,
            "aud": self.AUDIENCE,
        }
        return jwt.encode(payload, self._secret_key, algorithm=self.ALGORITHM)

    def verify(self, token: str) -> StreamTokenClaims:
        """Verifica y devuelve los claims del token de stream.

        Lanza StreamTokenError si el token es invalido o caducado.
        """
        try:
            payload = jwt.decode(
                token,
                self._secret_key,
                algorithms=[self.ALGORITHM],
                issuer=self.ISSUER,
                audience=self.AUDIENCE,
                options={
                    "require": ["exp", "iss", "aud", "sub", "media_id", "media_type"]
                },
            )
        except jwt.ExpiredSignatureError as exc:
            raise StreamTokenError("Token de stream caducado") from exc
        except jwt.InvalidIssuerError as exc:
            raise StreamTokenError(
                "Emisor (iss) invalido para token de stream"
            ) from exc
        except jwt.InvalidAudienceError as exc:
            raise StreamTokenError(
                "Audiencia (aud) invalida para token de stream"
            ) from exc
        except Exception as exc:  # jwt.DecodeError, InvalidSignatureError, etc.
            raise StreamTokenError("Token de stream invalido") from exc

        return StreamTokenClaims(
            sub=str(payload["sub"]),
            media_id=str(payload["media_id"]),
            media_type=str(payload["media_type"]),
            iss=str(payload["iss"]),
            aud=str(payload["aud"]),
            iat=int(payload["iat"]),
            exp=int(payload["exp"]),
        )
