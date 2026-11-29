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
from collections.abc import Callable, Iterator
from contextlib import contextmanager

# Asegura que la raíz del repo esté en el path al ejecutarse directamente.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.orm import Session
from src.bootstrap.container import (
    catalog_cache,
    discarded_session,
    metadata_provider,
    new_session,
    poster_service,
)
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.application.services.catalog_file_scanner import CatalogFileScanner
from src.catalog.application.use_cases.sync_catalog import (
    SyncCatalogUseCase,
    SyncResult,
)
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER
from src.shared.kernel.files import IFileSystem

logger = logging.getLogger("sync_catalog")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)


@contextmanager
def _sync_session(dry_run: bool) -> Iterator[Session]:
    """Una sesión propia, descartable en la simulación."""
    if dry_run:
        with discarded_session() as session:
            yield session
        return
    session = new_session()
    try:
        yield session
    finally:
        session.close()


class _LimitedScanner(CatalogFileScanner):
    """Entrega como máximo `limit` archivos por carpeta; sin límite si es None."""

    def __init__(
        self, files: IFileSystem, movies_folder: str | None, limit: int | None
    ) -> None:
        super().__init__(files, movies_folder=movies_folder)
        self._limit = limit

    def find_all_video_files(
        self,
        base_path: str | None,
        is_video_file: Callable[[str], bool] | None = None,
    ) -> list[str]:
        return super().find_all_video_files(base_path, is_video_file)[: self._limit]


def _build_use_case(session: Session, cache, limit: int | None) -> SyncCatalogUseCase:
    # Configurar dependencias
    unit_of_work = SqlAlchemyUnitOfWork(session)
    metadata = metadata_provider()
    poster = poster_service()
    parser = MediaFilenameParser()

    files = LocalFileSystem()

    return SyncCatalogUseCase(
        movie_reader=unit_of_work.movies,
        movie_writer=unit_of_work.movies,
        serie_reader=unit_of_work.series,
        serie_writer=unit_of_work.series,
        metadata_provider=metadata,
        poster_service=poster,
        filename_parser=parser,
        movies_folder=MOVIES_FOLDER,
        series_folder=SERIES_FOLDER,
        catalog_cache=cache,
        files=files,
        file_scanner=_LimitedScanner(files, MOVIES_FOLDER, limit),
        unit_of_work=unit_of_work,
    )


def _log_result(result: SyncResult) -> None:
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


def _log_constraint_checks() -> None:
    from sqlalchemy import inspect, text

    # Verificación de constraints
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
        inspector = inspect(session.get_bind())
        for table in ["movies", "series", "episodes"]:
            uniques = inspector.get_unique_constraints(table)
            logger.info(
                "UNIQUE constraints en %s: %s", table, [u["name"] for u in uniques]
            )

    finally:
        session.close()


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

    with _sync_session(dry_run) as session:
        cache = None if dry_run else catalog_cache()
        use_case = _build_use_case(session, cache, limit)
        result = await use_case.execute()

    _log_result(result)
    _log_constraint_checks()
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
