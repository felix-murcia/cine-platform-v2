"""Excepciones compartidas del dominio"""
from typing import Optional


class DomainException(Exception):
    """Excepción base del dominio"""
    pass


class NotFoundException(DomainException):
    """Recurso no encontrado"""
    def __init__(self, entity: str, entity_id: Optional[str] = None):
        self.entity = entity
        self.entity_id = entity_id
        message = f"{entity} not found"
        if entity_id:
            message = f"{entity} with id '{entity_id}' not found"
        super().__init__(message)


class ValidationException(DomainException):
    """Validación fallida"""
    pass


class UnauthorizedException(DomainException):
    """No autorizado"""
    pass


class ContentNotPlayableException(DomainException):
    """El contenido no puede reproducirse (archivo ausente o inaccesible)."""

    def __init__(self, entity: str, entity_id: Optional[str] = None):
        self.entity = entity
        self.entity_id = entity_id
        message = f"{entity} is not playable"
        if entity_id:
            message = f"{entity} with id '{entity_id}' is not playable"
        super().__init__(message)


class StreamTokenError(DomainException):
    """Token de stream invalido o caducado (firma, exp, iss, aud o claims faltantes)."""
    pass


from dataclasses import dataclass


@dataclass(frozen=True)
class StreamTokenClaims:
    """Claims de un token de stream (ADR-018)."""

    sub: str  # user_id
    media_id: str
    media_type: str
    iss: str
    aud: str
    iat: int
    exp: int