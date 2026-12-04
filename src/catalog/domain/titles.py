"""Comparación de títulos de catálogo."""

import re


def _normalize(title: str) -> str:
    return re.sub(r"[\W_]", "", title.casefold())


def same_title(first: str | None, second: str | None) -> bool:
    """Iguales sin atender a mayúsculas, espacios ni puntuación."""
    if not first or not second:
        return False
    return _normalize(first) == _normalize(second)
