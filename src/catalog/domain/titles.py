"""Comparación de títulos de catálogo."""

import re


def _normalize(title: str) -> str:
    return re.sub(r"[\W_]", "", title.casefold())


def same_title(first: str | None, second: str | None) -> bool:
    """Iguales sin atender a mayúsculas, espacios ni puntuación."""
    return bool(first and second) and _normalize(first) == _normalize(second)
