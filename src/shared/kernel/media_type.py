"""Enumerados compartidos del kernel de dominio."""

from enum import Enum


class MediaType(str, Enum):
    """Tipo de contenido multimedia (compartido entre bounded contexts)."""

    MOVIE = "movie"
    SERIE = "serie"
    EPISODE = "episode"
