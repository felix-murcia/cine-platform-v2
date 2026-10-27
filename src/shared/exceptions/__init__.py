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