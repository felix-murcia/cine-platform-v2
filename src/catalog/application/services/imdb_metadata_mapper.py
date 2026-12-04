"""Mapper for IMDb metadata onto catalog domain entities.

Pure application helper: no repositories, containers, framework, or infrastructure.
"""

from __future__ import annotations

import re
from typing import Any

from src.catalog.domain.models import Movie, Serie


class ImdbMetadataMapper:
    """Maps IMDb metadata dicts into Movie/Serie fields with current sync rules."""

    @staticmethod
    def needs_backfill_movie(movie: Movie) -> bool:
        """True si la película le falta al menos un campo clave de IMDb."""
        return any(
            getattr(movie, field) in (None, "")
            for field in (
                "plot",
                "genre",
                "director",
                "actors",
                "imdb_rating",
                "runtime",
            )
        )

    @staticmethod
    def needs_backfill_serie(serie: Serie) -> bool:
        """True si la serie le falta al menos un campo clave de IMDb."""
        return any(
            getattr(serie, field) in (None, "")
            for field in ("plot", "genre", "creator", "actors", "imdb_rating")
        )

    @staticmethod
    def apply_fields(obj: Any, mapping: dict[str, Any]) -> bool:
        """Aplica pares campo->valor a un objeto sin sobrescribir lo ya lleno.

        Retorna True si se modificó al menos un campo.
        """
        changed = False
        for field, value in mapping.items():
            if not hasattr(obj, field):
                continue
            current = getattr(obj, field)
            if value not in (None, "", "N/A") and current in (None, ""):
                setattr(obj, field, value)
                changed = True
        return changed

    @staticmethod
    def apply_imdb_movie(movie: Movie, metadata: dict[str, Any]) -> bool:
        """Aplica los campos de texto de IMDb a una película existente."""
        mapping = {
            "plot": metadata.get("Plot"),
            "genre": metadata.get("Genre"),
            "director": metadata.get("Director"),
            "actors": metadata.get("Actors"),
            "language": metadata.get("Language"),
            "country": metadata.get("Country"),
            "awards": metadata.get("Awards"),
            "box_office": metadata.get("BoxOffice"),
            "production": metadata.get("Production"),
            "poster": metadata.get("Poster"),
            "trailer_url": metadata.get("Trailer"),
        }
        changed = ImdbMetadataMapper.apply_fields(movie, mapping)

        year = metadata.get("Year")
        if year not in (None, "", "N/A") and movie.year is None:
            try:
                movie.year = int(str(year).split("–")[0].strip())
                changed = True
            except (TypeError, ValueError):
                pass

        rating = metadata.get("imdbRating")
        if (
            rating is not None
            and rating not in ("", "N/A")
            and movie.imdb_rating is None
        ):
            try:
                movie.imdb_rating = float(rating)
                changed = True
            except (TypeError, ValueError):
                pass

        runtime = metadata.get("Runtime")
        if runtime not in (None, "", "N/A") and movie.runtime is None:
            try:
                movie.runtime = int(str(runtime).split()[0])
                changed = True
            except (TypeError, ValueError):
                pass

        return changed

    @staticmethod
    def without_placeholders(metadata: dict[str, Any] | None) -> dict[str, Any] | None:
        """Los «N/A» de IMDb significan que no hay dato."""
        if not metadata:
            return metadata
        return {
            key: None if value == "N/A" else value for key, value in metadata.items()
        }

    @staticmethod
    def parse_year_range(value: Any) -> tuple[int | None, int | None]:
        """«2008», «2008–» o «2008–2013» → (inicio, fin)."""
        found = re.match(r"\s*(\d{4})(?:\s*[–-]\s*(\d{4}))?", str(value or ""))
        if not found:
            return None, None
        start, end = found.groups()
        return int(start), int(end) if end else None

    @staticmethod
    def apply_imdb_serie(serie: Serie, metadata: dict[str, Any]) -> bool:
        """Aplica los campos de texto de IMDb a una serie existente."""
        mapping = {
            "plot": metadata.get("Plot"),
            "genre": metadata.get("Genre"),
            "creator": metadata.get("Director"),
            "actors": metadata.get("Actors"),
            "poster": metadata.get("Poster"),
            "trailer_url": metadata.get("Trailer"),
        }
        changed = ImdbMetadataMapper.apply_fields(serie, mapping)

        start, end = ImdbMetadataMapper.parse_year_range(metadata.get("Year"))
        if serie.year_start in (None, start):
            years = {"year_start": start, "year_end": end}
            changed = ImdbMetadataMapper.apply_fields(serie, years) or changed

        rating = metadata.get("imdbRating")
        if (
            rating is not None
            and rating not in ("", "N/A")
            and serie.imdb_rating is None
        ):
            try:
                serie.imdb_rating = float(rating)
                changed = True
            except (TypeError, ValueError):
                pass

        return changed

    @staticmethod
    def copy_movie_fields(dest: Movie, src: Movie) -> None:
        """Copia todos los campos de `src` a `dest`, conservando el id de `dest`.

        Se usa cuando el imdb_id ya existe en otra fila: actualizamos la
        existente con los metadatos del nuevo archivo en lugar de insertar un
        duplicado que violaría UNIQUE(imdb_id).
        """
        dest.title = src.title
        dest.year = src.year
        dest.path = src.path
        dest.filename = src.filename
        dest.thumbnail = src.thumbnail
        dest.duration = src.duration
        dest.size = src.size
        dest.imdb_id = src.imdb_id
        dest.plot = src.plot
        dest.genre = src.genre
        dest.director = src.director
        dest.actors = src.actors
        dest.poster = src.poster
        dest.imdb_rating = src.imdb_rating
        dest.runtime = src.runtime
        dest.language = src.language
        dest.country = src.country
        dest.awards = src.awards
        dest.box_office = src.box_office
        dest.production = src.production
        dest.trailer_url = src.trailer_url
        dest.metadata_source = src.metadata_source
        dest.is_optimized = src.is_optimized
        dest.optimized_profile = src.optimized_profile
        dest.codec = src.codec
        dest.resolution = src.resolution
