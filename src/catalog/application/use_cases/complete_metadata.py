"""Caso de uso: rellenar los huecos de metadatos del catálogo (ADR-033)."""

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass

from src.catalog.application.services.imdb_metadata_mapper import (
    ImdbMetadataMapper,
)
from src.catalog.domain.ports.out.repositories import (
    IMovieRepository,
    ISerieRepository,
)
from src.catalog.domain.ports.out.services import IMetadataProvider

logger = logging.getLogger(__name__)


@dataclass
class CompletionResult:
    updated: int = 0
    unchanged: int = 0
    not_found: int = 0
    failed: int = 0


class CompleteMetadataUseCase:
    """Solo escribe campos vacíos. Los pósters no se tocan."""

    def __init__(
        self,
        movies: IMovieRepository,
        series: ISerieRepository,
        provider: IMetadataProvider,
        delay_seconds: float = 0.3,
    ):
        self._movies = movies
        self._series = series
        self._provider = provider
        self._delay = delay_seconds

    async def execute(self, dry_run: bool = False) -> CompletionResult:
        result = CompletionResult()
        for movie in self._movies.list_all():
            if movie.trailer_url and not ImdbMetadataMapper.needs_backfill_movie(movie):
                continue
            await self._complete(
                movie,
                (movie.title, movie.imdb_id, "movie", movie.year),
                ImdbMetadataMapper.apply_imdb_movie,
                None if dry_run else self._movies.update,
                result,
            )
        for serie in self._series.list_all():
            if serie.trailer_url and not ImdbMetadataMapper.needs_backfill_serie(serie):
                continue
            await self._complete(
                serie,
                (serie.name, serie.imdb_id, "serie", serie.year_start),
                ImdbMetadataMapper.apply_imdb_serie,
                None if dry_run else self._series.update,
                result,
            )
        return result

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
