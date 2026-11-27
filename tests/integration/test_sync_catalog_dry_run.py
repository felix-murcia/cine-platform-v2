"""`sync_catalog.py --dry-run` informa de los cambios sin persistir ninguno."""

import asyncio
import logging
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from scripts import sync_catalog
from sqlalchemy import text
from sqlalchemy.orm import sessionmaker
from src.bootstrap import session as session_module
from src.catalog.adapters.persistence.movie_model import MovieModel

pytestmark = pytest.mark.integration


def _titulos(factory, marca):
    with factory() as session:
        consulta = session.query(MovieModel.title).filter(
            MovieModel.title.contains(marca)
        )
        return sorted(titulo for (titulo,) in consulta)


def test_dry_run_informa_sin_persistir(engine, tmp_path, caplog):
    marca = f"DryRun{uuid4().hex[:8]}"
    carpeta = tmp_path / "movies" / "Accion"
    carpeta.mkdir(parents=True)
    (tmp_path / "series").mkdir()
    (carpeta / f"{marca} Nueva (2020).mp4").write_bytes(b"x")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(
            MovieModel(
                title=f"{marca} Huerfana",
                path=str(carpeta / "ausente.mp4"),
                filename=f"{marca}-ausente.mp4",
                metadata_source="imdb",
            )
        )
        session.commit()
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None
    cache = Mock()

    try:
        with (
            patch.object(session_module, "_engine", engine),
            patch.object(session_module, "_Session", factory),
            patch.object(sync_catalog, "MOVIES_FOLDER", str(tmp_path / "movies")),
            patch.object(sync_catalog, "SERIES_FOLDER", str(tmp_path / "series")),
            patch.object(sync_catalog, "metadata_provider", return_value=metadata),
            patch.object(sync_catalog, "poster_service"),
            patch.object(sync_catalog, "catalog_cache", return_value=cache),
            patch("asyncio.sleep", AsyncMock()),
            caplog.at_level(logging.INFO, logger="sync_catalog"),
        ):
            asyncio.run(sync_catalog.main(dry_run=True))

        assert "no la ejecutes con la aplicación en uso" in caplog.text
        assert "Creados:     1" in caplog.text
        assert "Eliminados:  1" in caplog.text
        assert _titulos(factory, marca) == [f"{marca} Huerfana"]
        cache.invalidate_all.assert_not_called()
    finally:
        with factory() as session:
            session.query(MovieModel).filter(MovieModel.title.contains(marca)).delete(
                synchronize_session=False
            )
            session.commit()


def test_la_sesion_descartable_limita_la_espera_por_bloqueos(engine):
    with (
        patch.object(session_module, "_engine", engine),
        patch.object(session_module, "_Session", sessionmaker(bind=engine)),
        session_module.discarded_session() as session,
    ):
        session.commit()
        assert session.execute(text("SHOW lock_timeout")).scalar() == "5s"


def test_la_ejecucion_real_persiste_el_borrado_de_huerfanos(engine, tmp_path):
    marca = f"Real{uuid4().hex[:8]}"
    carpeta = tmp_path / "movies" / "Accion"
    carpeta.mkdir(parents=True)
    (tmp_path / "series").mkdir()
    (carpeta / f"{marca} Nueva (2020).mp4").write_bytes(b"x")
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(
            MovieModel(
                title=f"{marca} Huerfana",
                path=str(carpeta / "ausente.mp4"),
                filename=f"{marca}-ausente.mp4",
                metadata_source="imdb",
            )
        )
        session.commit()
    metadata = AsyncMock()
    metadata.fetch_metadata.return_value = None

    try:
        with (
            patch.object(session_module, "_engine", engine),
            patch.object(session_module, "_Session", factory),
            patch.object(sync_catalog, "MOVIES_FOLDER", str(tmp_path / "movies")),
            patch.object(sync_catalog, "SERIES_FOLDER", str(tmp_path / "series")),
            patch.object(sync_catalog, "metadata_provider", return_value=metadata),
            patch.object(sync_catalog, "poster_service"),
            patch.object(sync_catalog, "catalog_cache"),
            patch("asyncio.sleep", AsyncMock()),
        ):
            asyncio.run(sync_catalog.main())

        assert _titulos(factory, marca) == [f"{marca} Nueva"]
    finally:
        with factory() as session:
            session.query(MovieModel).filter(MovieModel.title.contains(marca)).delete(
                synchronize_session=False
            )
            session.commit()
