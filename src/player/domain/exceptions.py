"""Errores de negocio de la reproducción."""

from src.shared.exceptions import DomainException


class DeviceNotDiscoveredError(DomainException):
    """El destino no lo ha descubierto el servidor."""


class CastTargetNotAllowedError(DeviceNotDiscoveredError):
    """El destino o la URL a reproducir no están permitidos."""


class CastFailedError(DomainException):
    """El dispositivo no aceptó la reproducción."""
