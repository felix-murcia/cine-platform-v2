"""Tests de caracterización para endpoints del optimizador que usan get_session.

Estos tests documentan el comportamiento HTTP actual ANTES de la migración a UoW.
Deben pasar tanto antes como después de la migración para garantizar que los
contratos HTTP no cambian.

Endpoints cubiertos:
- GET /api/v1/optimizer/jobs (list_jobs)
- GET /api/v1/optimizer/jobs/{job_id} (get_job)
- POST /api/v1/optimizer/jobs (create_job) - requiere admin + CSRF
- PUT /api/v1/optimizer/jobs/{job_id}/status (update_job_status) - requiere admin + CSRF
- POST /api/v1/optimizer/jobs/{job_id}/close (close_optimization_job)
"""

import pytest
from unittest.mock import MagicMock, patch
from uuid import uuid4
from fastapi.testclient import TestClient

from src.optimizer.domain.models import OptimizationJob
from src.user.domain.models import User, UserRole
from src.shared.kernel.unit_of_work import UnitOfWork

pytestmark = pytest.mark.usefixtures("sesion_admin")


def _mock_job(job_id=None, movie_id="3d4a9211-b6b7-5762-87fc-5426f3662be5", status="queued", profile="balanced",
              torrent_id="7", filename="test.mkv", input_path="/tmp/in.mkv",
              output_path="/tmp/out.mp4", result_file_path=None, error_message=None,
              category="movies", progress=0.0, created_at="2024-01-01T00:00:00",
              started_at=None, completed_at=None):
    """Crea un job mock con los atributos esperados por _job_out."""
    job = MagicMock()
    job.id = job_id or str(uuid4())
    job.movie_id = movie_id
    job.filename = filename
    job.status = status
    job.profile = profile
    job.progress = progress
    job.input_path = input_path
    job.output_path = output_path
    job.result_file_path = result_file_path
    job.error_message = error_message
    job.eta = None
    job.created_at = created_at
    job.started_at = started_at
    job.completed_at = completed_at
    job.category = category
    job.torrent_id = torrent_id
    return job


def _mock_optimizer_repo(jobs=None):
    """Crea un mock de repositorio de optimization_jobs."""
    mock_repo = MagicMock()
    mock_repo.list_jobs.return_value = jobs or []
    return mock_repo


def _mock_history_repo():
    """Crea un mock de repositorio de optimization_history."""
    mock_repo = MagicMock()
    mock_repo.add.side_effect = lambda e: e
    return mock_repo


def _mock_torrent_client():
    """Crea un mock de TransmissionClientAdapter."""
    mock_client = MagicMock()
    mock_torrent = MagicMock()
    mock_torrent.id = 7
    mock_torrent.name = "test"
    mock_torrent.files = [{"name": "test.mkv"}]
    mock_torrent.download_dir = "/downloads"
    mock_client.get_torrent.return_value = mock_torrent
    mock_client.remove_torrent.return_value = True
    return mock_client


def _mock_files_remover():
    """Crea un mock de DownloadedFilesRemover."""
    mock_remover = MagicMock()
    mock_remover.remove.return_value = ["/downloads/test.mkv"]
    return mock_remover


def _mock_uow(optimization_jobs_repo=None, optimization_history_repo=None):
    """Crea un mock de UnitOfWork con repositorios configurados."""
    mock_uow = MagicMock(spec=UnitOfWork)
    mock_uow.optimization_jobs = optimization_jobs_repo or _mock_optimizer_repo()
    mock_uow.optimization_history = optimization_history_repo or _mock_history_repo()
    mock_uow.commit = MagicMock()
    mock_uow.rollback = MagicMock()
    mock_uow.flush = MagicMock()
    return mock_uow


def _make_uow_dependency(mock_uow):
    """Crea un generador que yield el mock_uow para FastAPI dependency override."""
    def _get_uow_override():
        yield mock_uow
    return _get_uow_override


@pytest.fixture
def optimizer_test_client():
    """TestClient con mocks para servicios del optimizador (patrón optimizer_client)."""
    mock_queue = MagicMock()
    mock_encoder = MagicMock()
    mock_encoder.estimate_size.return_value = 987654

    with patch("src.optimizer.adapters.incoming.optimizer.encoder_service", return_value=mock_encoder), \
         patch("src.optimizer.adapters.incoming.optimizer.optimization_queue", return_value=mock_queue), \
         patch("src.optimizer.adapters.incoming.optimizer.torrent_optimizer_service"), \
         patch("src.optimizer.adapters.incoming.optimizer.torrent_client"), \
         patch("src.optimizer.adapters.incoming.optimizer.downloaded_files_remover"), \
         patch("src.optimizer.adapters.incoming.optimizer.encoder_service", return_value=mock_encoder):
        from server import app
        yield TestClient(app), mock_queue, mock_encoder


@pytest.fixture
def admin_optimizer_client(optimizer_test_client):
    """TestClient con usuario admin para endpoints protegidos."""
    client, mock_queue, mock_encoder = optimizer_test_client
    from src.shared.adapters.incoming import auth_deps

    admin = User(
        id="admin-1",
        email="admin@test.c",
        username="admin",
        role=UserRole.ADMIN,
        roles=["ROLE_ADMIN"],
        is_active=True,
    )
    app = client.app
    app.dependency_overrides[auth_deps.get_current_user] = lambda: admin
    app.dependency_overrides[auth_deps.require_admin] = lambda: admin
    app.dependency_overrides[auth_deps.require_csrf] = lambda: None
    yield client
    app.dependency_overrides.clear()


class TestListJobsEndpoint:
    """GET /api/v1/optimizer/jobs - list_jobs"""

    def test_list_jobs_retorna_lista_vacia(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        mock_uow = _mock_uow(optimization_jobs_repo=_mock_optimizer_repo([]))
        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.get("/api/v1/optimizer/jobs")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 0

    def test_list_jobs_retorna_jobs_existentes(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job1 = _mock_job(job_id=str(uuid4()), movie_id="3d4a9211-b6b7-5762-87fc-5426f3662be5", status="queued", profile="balanced")
        job2 = _mock_job(job_id=str(uuid4()), movie_id="be3e4a79-aced-5af7-8dc2-df36d2e66cb5", status="completed", profile="1080p", progress=100.0)

        mock_uow = _mock_uow(optimization_jobs_repo=_mock_optimizer_repo([job1, job2]))
        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.get("/api/v1/optimizer/jobs")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 2
        statuses = {j["status"] for j in data}
        assert statuses == {"queued", "completed"}


class TestGetJobEndpoint:
    """GET /api/v1/optimizer/jobs/{job_id} - get_job"""

    def test_get_job_existente_retorna_200(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())
        job = _mock_job(job_id=job_id, status="queued")

        mock_repo = _mock_optimizer_repo()
        mock_repo.get_by_id.return_value = job
        mock_uow = _mock_uow(optimization_jobs_repo=mock_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.get(f"/api/v1/optimizer/jobs/{job_id}")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == job_id
        assert data["status"] == "queued"

    def test_get_job_inexistente_retorna_404(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())

        mock_repo = _mock_optimizer_repo()
        mock_repo.get_by_id.return_value = None
        mock_uow = _mock_uow(optimization_jobs_repo=mock_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.get(f"/api/v1/optimizer/jobs/{job_id}")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 404
        data = resp.json()
        assert "detail" in data
        assert data["detail"] == "Job not found"


class TestCreateJobEndpoint:
    """POST /api/v1/optimizer/jobs - create_job (requiere admin + CSRF)"""

    def test_create_job_valido_retorna_201(self, admin_optimizer_client):
        client = admin_optimizer_client
        created_job = _mock_job(job_id=str(uuid4()), status="queued")

        mock_repo = _mock_optimizer_repo()
        mock_repo.save.return_value = created_job
        mock_uow = _mock_uow(optimization_jobs_repo=mock_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.optimization_queue") as mock_queue:
                mock_queue.return_value.enqueue.return_value = created_job

                resp = client.post(
                    "/api/v1/optimizer/jobs",
                    json={"movie_id": "3d4a9211-b6b7-5762-87fc-5426f3662be5", "status": "queued", "profile": "balanced"},
                )
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 201
        data = resp.json()
        assert data["movie_id"] == "3d4a9211-b6b7-5762-87fc-5426f3662be5"
        assert data["status"] == "queued"
        assert data["profile"] == "balanced"

    def test_create_job_sin_movie_id_retorna_422(self, admin_optimizer_client):
        client = admin_optimizer_client
        mock_uow = _mock_uow()

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.optimization_queue"):
                resp = client.post(
                    "/api/v1/optimizer/jobs",
                    json={"status": "queued", "profile": "balanced"},
                )
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 422


class TestUpdateJobStatusEndpoint:
    """PUT /api/v1/optimizer/jobs/{job_id}/status - update_job_status (requiere admin + CSRF)"""

    def test_update_job_status_valido_retorna_200(self, admin_optimizer_client):
        client = admin_optimizer_client
        job_id = str(uuid4())
        updated_job = _mock_job(job_id=job_id, status="running", progress=50.0)

        mock_repo = _mock_optimizer_repo()
        mock_repo.get_by_id.return_value = updated_job
        mock_repo.update.return_value = updated_job
        mock_uow = _mock_uow(optimization_jobs_repo=mock_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.put(
                f"/api/v1/optimizer/jobs/{job_id}/status",
                params={"status": "running"},
            )
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == job_id
        assert data["status"] == "running"

    def test_update_job_status_inexistente_retorna_404(self, admin_optimizer_client):
        client = admin_optimizer_client
        job_id = str(uuid4())

        mock_repo = _mock_optimizer_repo()
        mock_repo.get_by_id.return_value = None
        mock_uow = _mock_uow(optimization_jobs_repo=mock_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            resp = client.put(
                f"/api/v1/optimizer/jobs/{job_id}/status",
                params={"status": "running"},
            )
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 404


class TestCloseOptimizationJobEndpoint:
    """POST /api/v1/optimizer/jobs/{job_id}/close - close_optimization_job"""

    def test_close_job_completado_retorna_200(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())
        job = _mock_job(
            job_id=job_id,
            status="completed",
            torrent_id="7",
            input_path="/downloads/test.mkv",
            output_path="/media/movies/test-optimized.mp4",
            result_file_path="/media/movies/test-optimized.mp4",
        )
        history_entry = MagicMock()
        history_entry.id = str(uuid4())

        mock_job_repo = _mock_optimizer_repo()
        mock_job_repo.get_by_id.return_value = job

        mock_history_repo = _mock_history_repo()
        mock_history_repo.add.return_value = history_entry

        mock_uow = _mock_uow(
            optimization_jobs_repo=mock_job_repo,
            optimization_history_repo=mock_history_repo,
        )

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.torrent_client") as mock_torrent_client, \
                 patch("src.optimizer.adapters.incoming.optimizer.downloaded_files_remover") as mock_files_remover:

                mock_torrent_client.return_value = _mock_torrent_client()
                mock_files_remover.return_value = _mock_files_remover()

                resp = client.post(f"/api/v1/optimizer/jobs/{job_id}/close")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert "history_id" in data
        assert data["files_removed"] >= 0

    def test_close_job_activo_retorna_400(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())
        job = _mock_job(job_id=job_id, status="running")

        mock_job_repo = _mock_optimizer_repo()
        mock_job_repo.get_by_id.return_value = job

        mock_uow = _mock_uow(optimization_jobs_repo=mock_job_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.torrent_client"), \
                 patch("src.optimizer.adapters.incoming.optimizer.downloaded_files_remover"):

                resp = client.post(f"/api/v1/optimizer/jobs/{job_id}/close")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 400
        data = resp.json()
        assert "detail" in data
        assert "no se puede cerrar" in data["detail"].lower()

    def test_close_job_inexistente_retorna_404(self, optimizer_test_client):
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())

        mock_job_repo = _mock_optimizer_repo()
        mock_job_repo.get_by_id.return_value = None

        mock_uow = _mock_uow(optimization_jobs_repo=mock_job_repo)

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.torrent_client"), \
                 patch("src.optimizer.adapters.incoming.optimizer.downloaded_files_remover"):

                resp = client.post(f"/api/v1/optimizer/jobs/{job_id}/close")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 404
        data = resp.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    def test_close_job_sin_torrent_id_no_purga(self, optimizer_test_client):
        """Verifica que si el job no tiene torrent_id, no se llama a torrent_client ni files_remover."""
        client, mock_queue, _ = optimizer_test_client
        job_id = str(uuid4())
        job = _mock_job(
            job_id=job_id,
            status="completed",
            torrent_id=None,
            input_path=None,
            output_path="/media/movies/test-optimized.mp4",
            result_file_path="/media/movies/test-optimized.mp4",
        )
        history_entry = MagicMock()
        history_entry.id = str(uuid4())

        mock_job_repo = _mock_optimizer_repo()
        mock_job_repo.get_by_id.return_value = job

        mock_history_repo = _mock_history_repo()
        mock_history_repo.add.return_value = history_entry

        mock_uow = _mock_uow(
            optimization_jobs_repo=mock_job_repo,
            optimization_history_repo=mock_history_repo,
        )

        client.app.dependency_overrides[__import__("src.bootstrap.deps", fromlist=["get_uow"]).get_uow] = _make_uow_dependency(mock_uow)
        try:
            with patch("src.optimizer.adapters.incoming.optimizer.torrent_client") as mock_torrent_client, \
                 patch("src.optimizer.adapters.incoming.optimizer.downloaded_files_remover") as mock_files_remover:

                mock_torrent_client.return_value = _mock_torrent_client()
                mock_files_remover.return_value = _mock_files_remover()

                resp = client.post(f"/api/v1/optimizer/jobs/{job_id}/close")
        finally:
            client.app.dependency_overrides.clear()

        assert resp.status_code == 200
        data = resp.json()
        assert data["ok"] is True
        assert data["files_removed"] == 0
        mock_torrent_client.return_value.remove_torrent.assert_not_called()
        mock_files_remover.return_value.remove.assert_not_called()