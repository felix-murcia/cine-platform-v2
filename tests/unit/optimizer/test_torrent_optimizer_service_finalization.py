"""Tests del post-procesamiento y resolucion de input de TorrentOptimizerService."""
from pathlib import Path

from adapters.outgoing.services.torrent_optimizer_service import (
    TorrentOptimizerService,
)


class _FakeQueue:
    def get_status(self, job_id):
        return None

    def update_job(self, job):
        return job


def _service() -> TorrentOptimizerService:
    return TorrentOptimizerService(queue=_FakeQueue(), api=None)


def test_move_to_final_mueve_el_archivo_y_elimina_el_staging(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    staged = shared_dir / "Pelicula -optimized.mp4"
    staged.write_bytes(b"video")
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"

    moved = _service()._move_to_final(str(final_path), shared_dir=str(shared_dir))

    assert moved is True
    assert final_path.read_bytes() == b"video"
    assert not staged.exists()


def test_move_to_final_es_idempotente_si_ya_esta_en_destino(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"
    final_path.parent.mkdir(parents=True)
    final_path.write_bytes(b"video")

    moved = _service()._move_to_final(str(final_path), shared_dir=str(shared_dir))

    assert moved is True
    assert final_path.exists()


def test_move_to_final_falla_si_no_hay_origen_ni_destino(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"

    moved = _service()._move_to_final(str(final_path), shared_dir=str(shared_dir))

    assert moved is False
    assert not final_path.exists()


def test_is_usable_input_file_rechaza_directorios(tmp_path: Path):
    directory = tmp_path / "The Matrix (1999) [1080p]"
    directory.mkdir()

    assert _service()._is_usable_input_file(str(directory)) is False
    assert _service()._is_usable_input_file(str(directory / "no-existe.mp4")) is False
    assert _service()._is_usable_input_file(None) is False


def test_is_usable_input_file_acepta_ficheros(tmp_path: Path):
    video = tmp_path / "pelicula.mp4"
    video.write_bytes(b"video")

    assert _service()._is_usable_input_file(str(video)) is True


def test_compose_output_path_usa_categoria_y_nombre_sanitizado(monkeypatch):
    from adapters.outgoing.services import torrent_optimizer_service as module
    from src.optimizer.domain.models import OptimizationJob

    monkeypatch.setattr(module, "MOVIES_FOLDER", "/media/movies")
    job = OptimizationJob(
        output_path="Al Este Del Oeste (1984)-optimized",
        category="western",
    )

    result = _service()._compose_output_path(job)

    assert result == "/media/movies/western/Al-Este-Del-Oeste-(1984)-optimized.mp4"


def test_compose_output_path_sin_categoria_usa_la_raiz(monkeypatch):
    from adapters.outgoing.services import torrent_optimizer_service as module
    from src.optimizer.domain.models import OptimizationJob

    monkeypatch.setattr(module, "MOVIES_FOLDER", "/media/movies")
    job = OptimizationJob(output_path="The Matrix (1999)", category=None)

    result = _service()._compose_output_path(job)

    assert result == "/media/movies/The-Matrix-(1999)-optimized.mp4"


def test_move_to_final_no_toca_un_destino_que_ya_existe(tmp_path: Path):
    """A-09: la codificación nueva y el archivo de la biblioteca se conservan."""
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    staged = shared_dir / "peli.mp4"
    staged.write_bytes(b"nuevo")
    final_path = tmp_path / "movies" / "peli.mp4"
    final_path.parent.mkdir()
    final_path.write_bytes(b"biblioteca")

    assert _service()._move_to_final(str(final_path), shared_dir=str(shared_dir)) is False
    assert final_path.read_bytes() == b"biblioteca"
    assert staged.read_bytes() == b"nuevo"
