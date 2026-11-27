"""Script de sincronización completa del catálogo.

Recorre el filesystem (películas y series), consulta IMDb para metadatos,
descarga/converte pósters a AVIF y persiste todo en la base de datos.

Idempotente: no duplica entradas en reintentos. Si hay violación de constraint
(UNIQUE path/filename/imdb_id, NOT NULL) → log WARNING y continúa con el siguiente.

Uso (con variables de entorno cargadas):

    set -a && . ./.env.dev && set +a
    .venv/bin/python scripts/sync_catalog.py

Opciones:
  --limit N   Procesa como máximo N archivos (útil para pruebas).
  --dry-run   Ejecuta la sincronización en una transacción que se revierte:
              informa de lo que haría sin persistir ni tocar la caché. Consulta
              IMDb igual que una ejecución real y retiene los bloqueos de las
              filas afectadas hasta que termina: no la ejecutes con la
              aplicación en uso. Si espera más de 5 s un bloqueo ajeno, ese
              elemento falla y se informa como error.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager

# Asegura que la raíz del repo esté en el path al ejecutarse directamente.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.bootstrap.container import (
    catalog_cache,
    discarded_session,
    metadata_provider,
    new_session,
    poster_service,
)
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

logger = logging.getLogger("sync_catalog")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)


@contextmanager
def _sync_sessions(dry_run: bool) -> Iterator[list]:
    """Cuatro sesiones propias, o una sola descartable en la simulación."""
    if dry_run:
        with discarded_session() as session:
            yield [session] * 4
        return
    sessions = [new_session() for _ in range(4)]
    try:
        yield sessions
    finally:
        for session in sessions:
            session.close()


def _build_use_case(sessions: list, cache, limit: int | None) -> SyncCatalogUseCase:
    # Configurar dependencias
    movie_reader = PostgresMovieRepository(sessions[0], auto_commit=True)
    movie_writer = PostgresMovieRepository(sessions[1], auto_commit=True)
    serie_reader = PostgresSerieRepository(sessions[2], auto_commit=True)
    serie_writer = PostgresSerieRepository(sessions[3], auto_commit=True)
    metadata = metadata_provider()
    poster = poster_service()
    parser = MediaFilenameParser()

    use_case = SyncCatalogUseCase(
        movie_reader=movie_reader,
        movie_writer=movie_writer,
        serie_reader=serie_reader,
        serie_writer=serie_writer,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER,
        catalog_cache=cache,
        files=LocalFileSystem(),
    )

    # Si hay límite, monkey-patch _find_all_video_files
    if limit is not None:
        original_find = use_case._find_all_video_files

        def limited_find(base_path):
            files = original_find(base_path)
            return files[:limit]

        use_case._find_all_video_files = limited_find

    return use_case


async def main(limit: int | None = None, dry_run: bool = False) -> None:
    """Ejecuta la sincronización completa del catálogo."""
    logger.info(
        "Iniciando sincronización del catálogo (limit=%s, dry_run=%s)", limit, dry_run
    )

    if dry_run:
        logger.info("DRY RUN: no se persistirán cambios")
        logger.warning(
            "La simulación bloquea las filas afectadas hasta terminar: "
            "no la ejecutes con la aplicación en uso"
        )

    with _sync_sessions(dry_run) as sessions:
        cache = None if dry_run else catalog_cache()
        use_case = _build_use_case(sessions, cache, limit)
        result = await use_case.execute()

    logger.info("=" * 60)
    logger.info("RESULTADO DE SINCRONIZACIÓN")
    logger.info("=" * 60)
    logger.info("Procesados:  %d", result.processed)
    logger.info("Creados:     %d", result.created)
    logger.info("Actualizados: %d", result.updated)
    logger.info("Omitidos:    %d", result.skipped)
    logger.info("Eliminados:  %d", result.deleted)
    logger.info("Errores:     %d", len(result.errors))
    logger.info("IMDb OK:     %d", result.imdb_success)
    logger.info("IMDb Fail:   %d", result.imdb_failures)

    if result.errors:
        logger.warning("Errores detallados:")
        for err in result.errors:
            logger.warning("  - %s: %s", err.get("file"), err.get("error"))

    # Verificación de constraints
    from sqlalchemy import text

    session = new_session()
    try:
        # Verificar NOT NULL path/filename en movies
        empty_path = session.execute(
            text("SELECT COUNT(*) FROM movies WHERE path = ''")
        ).scalar()
        empty_filename = session.execute(
            text("SELECT COUNT(*) FROM movies WHERE filename = ''")
        ).scalar()
        null_path = session.execute(
            text("SELECT COUNT(*) FROM movies WHERE path IS NULL")
        ).scalar()
        null_filename = session.execute(
            text("SELECT COUNT(*) FROM movies WHERE filename IS NULL")
        ).scalar()
        null_title = session.execute(
            text("SELECT COUNT(*) FROM movies WHERE title IS NULL")
        ).scalar()

        logger.info("=" * 60)
        logger.info("VERIFICACIÓN DE CONSTRAINTS")
        logger.info("=" * 60)
        logger.info("movies.path = '':       %d (debe ser 0)", empty_path)
        logger.info("movies.filename = '':   %d (debe ser 0)", empty_filename)
        logger.info("movies.path IS NULL:    %d (debe ser 0)", null_path)
        logger.info("movies.filename IS NULL: %d (debe ser 0)", null_filename)
        logger.info("movies.title IS NULL:   %d (debe ser 0)", null_title)

        # Verificar constraints UNIQUE
        from sqlalchemy import inspect

        inspector = inspect(session.bind)
        for table in ["movies", "series", "episodes"]:
            uniques = inspector.get_unique_constraints(table)
            logger.info(
                "UNIQUE constraints en %s: %s", table, [u["name"] for u in uniques]
            )

    finally:
        session.close()

    logger.info("Sincronización completada.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Sincronizar catálogo Cine Platform V2"
    )
    parser.add_argument(
        "--limit", type=int, help="Máximo número de archivos a procesar"
    )
    parser.add_argument("--dry-run", action="store_true", help="No persistir cambios")
    args = parser.parse_args()

    asyncio.run(main(limit=args.limit, dry_run=args.dry_run))
