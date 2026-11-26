"""Utilidades compartidas de paginación"""

from src.shared.exceptions import ValidationException

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def validate_pagination(limit: int, offset: int, max_limit: int = MAX_LIMIT) -> None:
    """
    Valida parámetros de paginación.

    Raises:
        ValueError: si limit u offset están fuera de rango.
    """
    if limit <= 0:
        raise ValidationException("limit debe ser mayor que cero")
    if limit > max_limit:
        raise ValidationException(f"limit no puede superar {max_limit}")
    if offset < 0:
        raise ValidationException("offset no puede ser negativo")
