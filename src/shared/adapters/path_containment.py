"""Contencion lexica de rutas recibidas de fuera.

No resuelve enlaces simbolicos: los que existan dentro de la biblioteca los ha
creado el administrador y se consideran de confianza.
"""

import os


def is_within(path: str, bases: list[str]) -> bool:
    """True si la ruta absoluta queda dentro de alguna de las bases."""
    if not os.path.isabs(path):
        return False
    target = os.path.normpath(path)
    return any(
        os.path.commonpath([target, os.path.normpath(base)]) == os.path.normpath(base)
        for base in bases
    )


def is_single_segment(name: str) -> bool:
    """True si es un nombre simple: sin separadores ni referencias a carpetas."""
    return name not in ("", ".", "..") and os.path.basename(name) == name
