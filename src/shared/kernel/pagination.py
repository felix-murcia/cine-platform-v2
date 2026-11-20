"""Utilidades compartidas de paginación"""

DEFAULT_LIMIT = 20
MAX_LIMIT = 100


def validate_pagination(limit: int, offset: int, max_limit: int = MAX_LIMIT) -> None:
    """
    Valida parámetros de paginación.

    Raises:
        ValueError: si limit u offset están fuera de rango.
    """
    if limit <= 0:
        raise ValueError("limit debe ser mayor que cero")
    if limit > max_limit:
        raise ValueError(f"limit no puede superar {max_limit}")
    if offset < 0:
        raise ValueError("offset no puede ser negativo")
