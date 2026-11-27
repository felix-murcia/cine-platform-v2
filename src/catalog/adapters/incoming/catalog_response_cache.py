"""Caché de las respuestas JSON del catálogo."""

import logging
from collections.abc import Callable

logger = logging.getLogger(__name__)


def read_through[T](
    cached: T | None,
    compute: Callable[[], T],
    store: Callable[[T], object],
    what: str,
) -> T:
    """Devuelve lo cacheado o lo calcula y lo guarda.

    Un fallo al guardar se registra y no impide responder.
    """
    if cached is not None:
        return cached
    result = compute()
    try:
        store(result)
    except Exception:
        logger.warning("No se pudo guardar en caché %s", what, exc_info=True)
    return result
