"""Tests del repositorio de rastros de una descarga."""
import os
import tempfile
from unittest.mock import MagicMock

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.optimizer.adapters.persistence.download_trace_repository import (
    PostgresDownloadTraceRepository,
)
from src.optimizer.adapters.persistence.optimization_job_model import OptimizationJobModel


@pytest.fixture
def session() -> Session:
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}")
    OptimizationJobModel.__table__.create(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    sess = factory()
    try:
        yield sess
    finally:
        sess.close()
        os.unlink(path)


def _job(job_id: str, torrent_id=None, filename="Movie.mkv", status="completed"):
    return OptimizationJobModel(
        id=job_id,
        movie_id="movie-1",
        status=status,
        profile="balanced",
        torrent_id=torrent_id,
        filename=filename,
    )


class TestPostgresDownloadTraceRepository:
    def test_lista_solo_los_jobs_del_torrent(self, session):
        session.add_all(
            [
                _job("job-1", torrent_id="7"),
                _job("job-2", torrent_id="8"),
            ]
        )
        session.commit()

        traces = PostgresDownloadTraceRepository(session).list_by_torrent("7")

        assert [t.id for t in traces] == ["job-1"]
        assert traces[0].torrent_id == "7"

    def test_incluye_jobs_legacy_sin_torrent_id_con_el_mismo_nombre(self, session):
        session.add_all(
            [
                _job("legacy", torrent_id=None, filename="Movie.mkv"),
                _job("otro", torrent_id=None, filename="Otra.mkv"),
            ]
        )
        session.commit()

        traces = PostgresDownloadTraceRepository(session).list_by_torrent(
            "7", "Movie.mkv"
        )

        assert [t.id for t in traces] == ["legacy"]

    def test_borra_solo_los_jobs_indicados(self, session):
        session.add_all([_job("job-1", torrent_id="7"), _job("job-2", torrent_id="7")])
        session.commit()
        repo = PostgresDownloadTraceRepository(session)

        assert repo.delete_many(["job-1"]) == 1
        restantes = session.query(OptimizationJobModel).all()
        assert [j.id for j in restantes] == ["job-2"]

    def test_delete_many_sin_ids_no_hace_nada(self, session):
        assert PostgresDownloadTraceRepository(session).delete_many([]) == 0

    def test_cancel_delega_en_el_optimizador_que_detiene_ffmpeg(self, session):
        optimizer = MagicMock()
        optimizer.cancel_optimization.return_value = True
        repo = PostgresDownloadTraceRepository(session, optimizer=optimizer)

        assert repo.cancel("job-1") is True
        optimizer.cancel_optimization.assert_called_once_with("job-1")

    def test_cancel_sin_optimizador_devuelve_false(self, session):
        assert PostgresDownloadTraceRepository(session).cancel("job-1") is False
