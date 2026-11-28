"""Puerto: lo que el optimizador necesita saber de una película."""

from typing import Any, Protocol


class IMoviePaths(Protocol):
    def get_by_id(self, movie_id: str) -> Any:
        """Película con atributo `path`, o None."""
