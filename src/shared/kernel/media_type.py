"""Enumerados compartidos del kernel de dominio."""

from enum import Enum

from src.shared.exceptions import ValidationException


class MediaType(str, Enum):
    """Tipo de contenido multimedia (compartido entre bounded contexts)."""

    MOVIE = "movie"
    SERIE = "serie"
    EPISODE = "episode"

    @classmethod
    def _missing_(cls, value):
        raise ValidationException(f"media_type no valido: {value}")
