"""Tests TDD para JWTService (Fase 1 de Sprint A).

Verifica firma, exp, iss y aud. Un token sin iss o aud no se considera
valido; la verificacion sin estas claims es decorativa.
"""
import time

import jwt
import pytest

from src.user.adapters.outgoing.jwt_service import JWTService
from src.shared.config import SECRET_KEY


class TestJWTService:
    """JWTService - emision y verificacion de tokens."""

    def setup_method(self):
        self.service = JWTService(secret_key=SECRET_KEY, expire_minutes=15)

    def test_sign_token_incluye_iss_y_aud(self):
        """El token firmado debe llevar iss y aud."""
        token = self.service.sign_token({"sub": "u1", "email": "a@example.com"})
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=["HS256"],
            issuer=JWTService.ISSUER,
            audience=JWTService.AUDIENCE,
            options={"verify_signature": True, "verify_exp": False},
        )
        assert payload["iss"] == JWTService.ISSUER
        assert payload["aud"] == JWTService.AUDIENCE
        assert payload["sub"] == "u1"
        assert payload["email"] == "a@example.com"

    def test_decode_token_valida_firma(self):
        """Token con firma invalida se rechaza."""
        token = self.service.sign_token({"sub": "u1"})
        token_tocado = token[:-5] + "XXXXX"
        assert self.service.decode_token(token_tocado) is None

    def test_decode_token_valida_expiracion(self):
        """Token expirado se rechaza."""
        service_corto = JWTService(secret_key=SECRET_KEY, expire_minutes=0)
        token = service_corto.sign_token({"sub": "u1"})
        time.sleep(1)
        assert service_corto.decode_token(token) is None

    def test_decode_token_rechaza_sin_iss(self):
        """Token sin iss no es valido."""
        token_sin_iss = jwt.encode(
            {"sub": "u1", "aud": JWTService.AUDIENCE, "exp": 9999999999},
            SECRET_KEY,
            algorithm="HS256",
        )
        assert self.service.decode_token(token_sin_iss) is None

    def test_decode_token_rechaza_sin_aud(self):
        """Token sin aud no es valido."""
        token_sin_aud = jwt.encode(
            {"sub": "u1", "iss": JWTService.ISSUER, "exp": 9999999999},
            SECRET_KEY,
            algorithm="HS256",
        )
        assert self.service.decode_token(token_sin_aud) is None

    def test_decode_token_rechaza_otro_secreto(self):
        """Token firmado con otro secreto se rechaza."""
        token = jwt.encode(
            {"sub": "u1", "iss": JWTService.ISSUER, "aud": JWTService.AUDIENCE, "exp": 9999999999},
            "otro-secreto",
            algorithm="HS256",
        )
        assert self.service.decode_token(token) is None

    def test_decode_token_valido_devuelve_payload(self):
        """Token valido se decodifica y devuelve sus claims."""
        token = self.service.sign_token({"sub": "u1", "role": "admin"})
        payload = self.service.decode_token(token)
        assert payload is not None
        assert payload["sub"] == "u1"
        assert payload["role"] == "admin"
        assert payload["iss"] == JWTService.ISSUER
        assert payload["aud"] == JWTService.AUDIENCE
