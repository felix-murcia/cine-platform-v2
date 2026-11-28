"""Tests de integración PostgreSQL - Atomicidad UoW para close_optimization_job.

Valida que las operaciones de job_repo + history_repo comparten la misma sesión
y que commit/rollback funciona correctamente.

Usa session_with_commit para permitir commit real y verificación entre sesiones.
"""

from uuid import UUID
import pytest
from sqlalchemy.orm import Session
from unittest.mock import MagicMock

from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.optimizer.adapters.persistence.optimizer_repository import (
    PostgresOptimizationJobRepository,
)
from src.optimizer.adapters.persistence.optimization_history_repository import (
    PostgresOptimizationHistoryRepository,
)
from src.optimizer.application.use_cases.close_optimization_job import (
    CloseOptimizationJobUseCase,
)
from src.optimizer.domain.models import OptimizationJob, OptimizationHistoryEntry
from src.download.domain.ports.out import IDownloadedFilesRemover, ITorrentClient
from src.shared.kernel.unit_of_work import UnitOfWork
from uuid import uuid4
from datetime import UTC, datetime
from src.shared.adapters.local_file_system import LocalFileSystem


def _make_job(movie_id="561ad64b-bc5c-5450-b994-6023f7052b25", torrent_id="999", status="completed"):
    job = OptimizationJob(
        movie_id=movie_id,
        status=status,
        profile="balanced",
        torrent_id=torrent_id,
        filename="test.mkv",
        input_path="/tmp/in.mkv",
        output_path="/tmp/out.mp4",
        result_file_path="/tmp/out.mp4",
        category="test",
    )
    return job


def _make_history_entry(job_id, torrent_id="999"):
    return OptimizationHistoryEntry(
        id=str(uuid4()),
        job_id=job_id,
        status="completed",
        created_at=datetime.now(UTC),
        torrent_id=torrent_id,
        torrent_name="test",
        movie_name="test",
        category="test",
        input_file="/tmp/in.mkv",
        output_file="/tmp/out.mp4",
        output_filename="out.mp4",
        profile="balanced",
        optimization_start=datetime.now(UTC),
        optimization_end=datetime.now(UTC),
        optimization_duration_seconds=60,
        file_size_bytes=1000,
        original_size_bytes=2000,
        compression_ratio=50.0,
    )


def _mock_torrent_client(torrent_id=999):
    mock_torrent_client = MagicMock(spec=ITorrentClient)
    mock_torrent = MagicMock()
    mock_torrent.id = torrent_id
    mock_torrent.name = "test"
    mock_torrent.files = [{"name": "test.mkv"}]
    mock_torrent.download_dir = "/downloads"
    mock_torrent_client.get_torrent.return_value = mock_torrent
    mock_torrent_client.remove_torrent.return_value = True
    return mock_torrent_client


def _mock_files_remover():
    mock_files_remover = MagicMock(spec=IDownloadedFilesRemover)
    mock_files_remover.remove.return_value = ["/downloads/test.mkv"]
    return mock_files_remover


class TestOptimizerUoWAtomicity:
    """Tests de atomicidad transaccional para el dominio Optimizer."""

    def test_uow_shares_session_between_job_and_history_repos(self, session):
        """Verifica que job_repo y history_repo usan la misma sesión."""
        uow = SqlAlchemyUnitOfWork(session)

        job_repo = uow.optimization_jobs
        history_repo = uow.optimization_history

        assert job_repo._session is session
        assert history_repo._session is session
        assert job_repo._session is history_repo._session

    def test_uow_commit_persiste_ambos_repositorios(self, session_with_commit):
        """Verifica que commit persiste escrituras en ambos repositorios."""
        uow = SqlAlchemyUnitOfWork(session_with_commit)
        job_repo = uow.optimization_jobs
        history_repo = uow.optimization_history

        # Crear y guardar un job
        job = _make_job(movie_id="1e953c94-c5f0-57d1-b68c-f16618708645", torrent_id="999")
        saved_job = job_repo.save(job)

        # Crear y guardar una entrada de historial
        entry = _make_history_entry(str(saved_job.id), "999")
        history_repo.add(entry)

        # Commit - ambas escrituras deben persistir
        uow.commit()

        # Verificar en nueva sesión que ambos existen
        session2 = Session(bind=session_with_commit.get_bind().engine)
        try:
            job_repo2 = PostgresOptimizationJobRepository(session2)
            history_repo2 = PostgresOptimizationHistoryRepository(session2)

            found_job = job_repo2.get_by_id(str(saved_job.id))
            assert found_job is not None
            assert found_job.movie_id == UUID("1e953c94-c5f0-57d1-b68c-f16618708645")

            found_entries = history_repo2.list_entries()
            assert len(found_entries) == 1
            assert found_entries[0].job_id == str(saved_job.id)
        finally:
            session2.close()

    def test_uow_rollback_descarta_ambos_repositorios(self, session_with_commit):
        """Verifica que rollback descarta escrituras en ambos repositorios."""
        uow = SqlAlchemyUnitOfWork(session_with_commit)
        job_repo = uow.optimization_jobs
        history_repo = uow.optimization_history

        # Crear y guardar un job
        job = _make_job(movie_id="76307371-c34e-5894-8504-e5515c8b22c5", torrent_id="888")
        saved_job = job_repo.save(job)

        # Crear y guardar una entrada de historial
        entry = _make_history_entry(str(saved_job.id), "888")
        history_repo.add(entry)

        # Rollback - ambas escrituras deben descartarse
        uow.rollback()

        # Verificar en nueva sesión que NO existen
        session2 = Session(bind=session_with_commit.get_bind().engine)
        try:
            job_repo2 = PostgresOptimizationJobRepository(session2)
            history_repo2 = PostgresOptimizationHistoryRepository(session2)

            found_job = job_repo2.get_by_id(str(saved_job.id))
            assert found_job is None

            found_entries = history_repo2.list_entries()
            assert len(found_entries) == 0
        finally:
            session2.close()

    def test_close_optimization_job_atomicidad_bd(self, session_with_commit):
        """Test de integración completo: close_optimization_job con UoW real."""
        # Configurar job en BD
        uow_setup = SqlAlchemyUnitOfWork(session_with_commit)
        job_repo = uow_setup.optimization_jobs

        job = _make_job(movie_id="a25e3234-c7e8-53b6-a4b9-78e2462c0b28", torrent_id="777")
        saved_job = job_repo.save(job)
        uow_setup.commit()
        job_id = str(saved_job.id)

        # Mocks para servicios externos
        mock_torrent_client = _mock_torrent_client(777)
        mock_files_remover = _mock_files_remover()

        # Ejecutar Use Case con nuevo UoW (simula request nuevo)
        uow2 = SqlAlchemyUnitOfWork(session_with_commit)
        use_case = CloseOptimizationJobUseCase(
            uow=uow2,
            torrent_client=mock_torrent_client,
            files_remover=mock_files_remover, files=LocalFileSystem())

        result = use_case.execute(job_id)

        # Verificar resultado
        assert result["ok"] is True
        assert "history_id" in result
        assert result["files_removed"] == 1

        # Verificar en nueva sesión: job borrado, historia creada
        session3 = Session(bind=session_with_commit.get_bind().engine)
        try:
            job_repo3 = PostgresOptimizationJobRepository(session3)
            history_repo3 = PostgresOptimizationHistoryRepository(session3)

            # Job debe haber sido borrado
            found_job = job_repo3.get_by_id(job_id)
            assert found_job is None

            # Historia debe existir
            found_entries = history_repo3.list_entries()
            assert len(found_entries) == 1
            assert found_entries[0].job_id == job_id
            assert found_entries[0].torrent_id == "777"
        finally:
            session3.close()

    def test_close_optimization_job_rollback_si_falla_borrado(self, session_with_commit):
        """El historial ya escrito se descarta si falla el borrado del job."""
        # Configurar job en BD
        uow_setup = SqlAlchemyUnitOfWork(session_with_commit)
        job_repo = uow_setup.optimization_jobs

        job = _make_job(movie_id="c59d2f80-3e27-57f1-bba2-7c7b1f678d84", torrent_id="666")
        saved_job = job_repo.save(job)
        uow_setup.commit()
        job_id = str(saved_job.id)

        # Mocks
        mock_torrent_client = _mock_torrent_client(666)
        mock_files_remover = _mock_files_remover()

        # Ejecutar el caso de uso con un borrado que falla tras escribir el historial
        uow2 = SqlAlchemyUnitOfWork(session_with_commit)
        # Sobrescribir optimization_jobs.delete para que falle
        def failing_delete(job_id):
            raise Exception("Simulated DB error")

        uow2.optimization_jobs.delete = failing_delete

        use_case = CloseOptimizationJobUseCase(
            uow=uow2,
            torrent_client=mock_torrent_client,
            files_remover=mock_files_remover, files=LocalFileSystem())

        # Debe lanzar excepción y hacer rollback
        with pytest.raises(Exception, match="Simulated DB error"):
            use_case.execute(job_id)
        uow2.rollback()

        # Verificar en nueva sesión: job NO debe haber sido borrado (rollback)
        session3 = Session(bind=session_with_commit.get_bind().engine)
        try:
            job_repo3 = PostgresOptimizationJobRepository(session3)
            assert PostgresOptimizationHistoryRepository(session3).list_entries() == []
            found_job = job_repo3.get_by_id(job_id)
            assert found_job is not None  # Rollback: job sigue existiendo
        finally:
            session3.close()