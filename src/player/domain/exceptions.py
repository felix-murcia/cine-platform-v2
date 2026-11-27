"""Errores de negocio de la reproducción."""

from src.shared.exceptions import DomainException


class DeviceNotDiscoveredError(DomainException):
    """El destino no lo ha descubierto el servidor."""


class CastFailedError(DomainException):
    """El dispositivo no aceptó la reproducción."""
