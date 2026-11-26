"""Errores de negocio de la identidad."""

from src.shared.exceptions import DomainException


class OAuthLoginError(DomainException):
    """El proveedor OAuth2 no permite completar el inicio de sesión."""


class InactiveUserError(DomainException):
    """La cuenta está desactivada."""
