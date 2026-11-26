"""Value objects del dominio de catálogo"""

from dataclasses import dataclass, replace

from src.shared.exceptions import ValidationException

MIN_YEAR = 1888
MAX_YEAR = 2100


@dataclass(frozen=True)
class MovieFilter:
    """Criterios de filtrado combinables para el catálogo de películas."""

    genre: str | None = None
    year: int | None = None
    optimized_only: bool = False

    def normalized(self) -> "MovieFilter":
        """Devuelve una copia con los criterios normalizados."""
        genre = self.genre.strip() if self.genre else None
        if not genre:
            genre = None
        return replace(self, genre=genre)

    def is_empty(self) -> bool:
        """True si no se aplica ningún criterio de filtrado."""
        normalized = self.normalized()
        return (
            normalized.genre is None
            and normalized.year is None
            and not normalized.optimized_only
        )

    def validate(self) -> None:
        """Valida los criterios de filtrado.

        Raises:
            ValueError: si algún criterio está fuera de rango.
        """
        if self.year is not None and not (MIN_YEAR <= self.year <= MAX_YEAR):
            raise ValidationException(f"year debe estar entre {MIN_YEAR} y {MAX_YEAR}")
