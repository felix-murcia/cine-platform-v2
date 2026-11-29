"""Tests unitarios de StreamTokenService (ADR-018).

Tests aislados: no tocan JWTService, no tocan la sesion, no tocan HTTP.
"""
import time

import jwt
import pytest

from src.player.adapters.outgoing.stream_token_service import (
    StreamTokenService,
    StreamTokenError,
)
from src.shared.config import STREAM_SIGNING_KEY, DEFAULT_SECRET_KEY
from src.shared.exceptions import StreamTokenClaims

# Clave de sesion (SECRET_KEY) para probar que un token de sesion no sirve como token de stream.
SESSION_SECRET_KEY = DEFAULT_SECRET_KEY


class TestStreamTokenService:
    """Servicio de tokens de stream, clave propia (STREAM_SIGNING_KEY)."""

    def test_sign_y_verify_feliz(self):
        service = StreamTokenService()
        token = service.sign(user_id="u1", media_id="m1", media_type="movie")
        claims = service.verify(token)
        assert claims.sub == "u1"
        assert claims.media_id == "m1"
        assert claims.media_type == "movie"
        assert claims.iss == "cine-platform-stream"
        assert claims.aud == "cine-platform-stream"
        assert claims.iat <= claims.exp
        assert claims.exp - claims.iat == 6 * 60 * 60  # 6 h (ADR-018)

    def test_token_caducado_401(self):
        service = StreamTokenService()
        now = int(time.time())
        payload = {
            "sub": "u1",
            "media_id": "m1",
            "media_type": "movie",
            "iat": now - 20 * 60,
            "exp": now - 10 * 60,  # caducado hace 10 min
            "iss": "cine-platform-stream",
            "aud": "cine-platform-stream",
        }
        token = jwt.encode(payload, STREAM_SIGNING_KEY, algorithm="HS256")
        with pytest.raises(StreamTokenError, match="caducado"):
            service.verify(token)

    def test_iss_incorrecto_rechazado(self):
        service = StreamTokenService()
        payload = {
            "sub": "u1",
            "media_id": "m1",
            "media_type": "movie",
            "iat": int(time.time()),
            "exp": int(time.time()) + 10 * 60,
            "iss": "cine-platform",  # iss de sesion, no de stream
            "aud": "cine-platform-stream",
        }
        token = jwt.encode(payload, STREAM_SIGNING_KEY, algorithm="HS256")
        with pytest.raises(StreamTokenError, match="Emisor"):
            service.verify(token)

    def test_aud_incorrecto_rechazado(self):
        service = StreamTokenService()
        payload = {
            "sub": "u1",
            "media_id": "m1",
            "media_type": "movie",
            "iat": int(time.time()),
            "exp": int(time.time()) + 10 * 60,
            "iss": "cine-platform-stream",
            "aud": "cine-platform-api",  # aud de sesion, no de stream
        }
        token = jwt.encode(payload, STREAM_SIGNING_KEY, algorithm="HS256")
        with pytest.raises(StreamTokenError, match="Audiencia"):
            service.verify(token)

    def test_firma_con_otra_clave_rechazada(self):
        service_ok = StreamTokenService()
        token = service_ok.sign(user_id="u1", media_id="m1", media_type="movie")
        service_otra = StreamTokenService(secret_key="otra-clave-distinta-12345")
        with pytest.raises(StreamTokenError, match="invalido"):
            service_otra.verify(token)

    def test_token_de_sesion_no_sirve_como_stream(self):
        """Un JWT de sesion (SECRET_KEY, iss=cine-platform) no pasa verify de stream."""
        from src.user.adapters.outgoing.jwt_service import JWTService

        jwt_svc = JWTService(secret_key=SESSION_SECRET_KEY)
        token_sesion = jwt_svc.sign_token({"sub": "u1", "role": "user"})
        service = StreamTokenService()
        with pytest.raises(StreamTokenError):
            service.verify(token_sesion)

    def test_claims_faltantes_rechazados(self):
        service = StreamTokenService()
        now = int(time.time())
        payload = {
            "sub": "u1",
            "media_id": "m1",
            # falta media_type, iat, exp, iss, aud
        }
        token = jwt.encode(payload, STREAM_SIGNING_KEY, algorithm="HS256")
        with pytest.raises(StreamTokenError):
            service.verify(token)

    def test_verify_nunca_devuelve_none(self):
        service = StreamTokenService()
        assert service.verify(service.sign("u1", "m1", "movie")) is not None
