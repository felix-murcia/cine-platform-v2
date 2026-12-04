"""Caso de uso: rellenar los huecos de metadatos del catálogo (ADR-033)."""

import asyncio
import logging
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import islice

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.ports.out.repositories import (
    IMovieRepository,
    ISerieRepository,
)
from src.catalog.domain.ports.out.services import IMetadataProvider
from src.catalog.domain.titles import same_title

logger = logging.getLogger(__name__)

# Un bloqueo o una cuota agotada no se arreglan insistiendo.
_MAX_FAILURES_IN_A_ROW = 3


@dataclass
class CompletionResult:
    updated: int = 0
    unchanged: int = 0
    not_found: int = 0
    failed: int = 0
    aborted: bool = False


def _apply_with_year(movie, metadata: dict) -> bool:
    """Completa huecos y corrige el año, solo si el título coincide exactamente."""
    changed = ImdbMetadataMapper.apply_imdb_movie(movie, metadata)
    year, _ = ImdbMetadataMapper.parse_year_range(metadata.get("Year"))
    titles = (metadata.get("Title"), metadata.get("OriginalTitle"))
    if not year or year == movie.year:
        return changed
    if not any(same_title(title, movie.title) for title in titles):
        return changed
    logger.info("Año de '%s': %s -> %s", movie.title, movie.year, year)
    movie.year = year
    return True


class CompleteMetadataUseCase:
    """Escribe campos vacíos y, si se pide, corrige años. No toca pósters."""

    def __init__(
        self,
        movies: IMovieRepository,
        series: ISerieRepository,
        provider: IMetadataProvider,
        delay_seconds: float = 1.0,
    ):
        self._movies = movies
        self._series = series
        self._provider = provider
        self._delay = delay_seconds

    async def execute(
        self,
        dry_run: bool = False,
        limit: int | None = None,
        fix_years: bool = False,
    ) -> CompletionResult:
        result = CompletionResult()
        failures_in_a_row = 0
        for item, query, apply, save in islice(self._pending(fix_years), limit):
            failed_before = result.failed
            await self._complete(item, query, apply, None if dry_run else save, result)
            failed = result.failed > failed_before
            failures_in_a_row = failures_in_a_row + 1 if failed else 0
            if failures_in_a_row == _MAX_FAILURES_IN_A_ROW:
                result.aborted = True
                logger.error("Detenido tras %d fallos seguidos", failures_in_a_row)
                break
        return result

    def _pending(self, fix_years: bool) -> Iterator[tuple]:
        """Con `fix_years` se revisan todas las películas y ninguna serie."""
        apply_movie = (
            _apply_with_year if fix_years else ImdbMetadataMapper.apply_imdb_movie
        )
        for movie in self._movies.list_all():
            complete = movie.trailer_url and not (
                ImdbMetadataMapper.needs_backfill_movie(movie)
            )
            if complete and not fix_years:
                continue
            query = (movie.title, movie.imdb_id, "movie", movie.year)
            yield movie, query, apply_movie, self._movies.update
        for serie in [] if fix_years else self._series.list_all():
            if serie.trailer_url and not ImdbMetadataMapper.needs_backfill_serie(serie):
                continue
            query = (serie.name, serie.imdb_id, "serie", serie.year_start)
            yield serie, query, ImdbMetadataMapper.apply_imdb_serie, self._series.update

    async def _complete(
        self,
        item,
        query: tuple,
        apply: Callable,
        save: Callable | None,
        result: CompletionResult,
    ) -> None:
        await asyncio.sleep(self._delay)
        title = query[0]
        try:
            metadata = ImdbMetadataMapper.without_placeholders(
                await self._provider.fetch_metadata(*query)
            )
            if not metadata:
                result.not_found += 1
                logger.warning("Sin metadatos para '%s'", title)
                return
            if not apply(item, {**metadata, "Poster": None}):
                result.unchanged += 1
                return
            if save:
                save(item)
            result.updated += 1
        except Exception:
            result.failed += 1
            logger.exception("Error completando '%s'", title)
