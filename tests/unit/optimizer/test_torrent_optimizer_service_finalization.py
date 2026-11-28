"""Tests del post-procesamiento y resolucion de input de TorrentOptimizerService."""

from pathlib import Path

import pytest
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.adapters.outgoing.optimized_library import FilesystemOptimizedLibrary
from src.optimizer.domain.models import OptimizationJob


def _library(shared_dir="/shared/outputs", movies="/media/movies"):
    return FilesystemOptimizedLibrary(str(movies), shared_outputs=str(shared_dir))


def test_move_to_final_mueve_el_archivo_y_elimina_el_staging(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    staged = shared_dir / "Pelicula -optimized.mp4"
    staged.write_bytes(b"video")
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"

    moved = _library(shared_dir).publish(str(final_path))

    assert moved is True
    assert final_path.read_bytes() == b"video"
    assert not staged.exists()


def test_move_to_final_es_idempotente_si_ya_esta_en_destino(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"
    final_path.parent.mkdir(parents=True)
    final_path.write_bytes(b"video")

    moved = _library(shared_dir).publish(str(final_path))

    assert moved is True
    assert final_path.exists()


def test_move_to_final_falla_si_no_hay_origen_ni_destino(tmp_path: Path):
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    final_path = tmp_path / "movies" / "sci_fi" / "Pelicula -optimized.mp4"

    moved = _library(shared_dir).publish(str(final_path))

    assert moved is False
    assert not final_path.exists()


def test_is_usable_input_file_rechaza_directorios(tmp_path: Path):
    directory = tmp_path / "The Matrix (1999) [1080p]"
    directory.mkdir()

    assert (
        FilesystemInputFiles([], allowed_bases=["/"]).is_file(str(directory)) is False
    )
    assert (
        FilesystemInputFiles([], allowed_bases=["/"]).is_file(
            str(directory / "no-existe.mp4")
        )
        is False
    )
    assert FilesystemInputFiles([], allowed_bases=["/"]).is_file(None) is False


def test_is_usable_input_file_acepta_ficheros(tmp_path: Path):
    video = tmp_path / "pelicula.mp4"
    video.write_bytes(b"video")

    assert FilesystemInputFiles([], allowed_bases=["/"]).is_file(str(video)) is True


def test_compose_output_path_usa_categoria_y_nombre_sanitizado():
    job = OptimizationJob(
        output_path="Al Este Del Oeste (1984)-optimized",
        category="western",
    )

    result = _library().destination(job)

    assert result == "/media/movies/western/Al-Este-Del-Oeste-(1984)-optimized.mp4"


def test_compose_output_path_sin_categoria_usa_la_raiz():
    job = OptimizationJob(output_path="The Matrix (1999)", category=None)

    result = _library().destination(job)

    assert result == "/media/movies/The-Matrix-(1999)-optimized.mp4"


@pytest.mark.parametrize(
    "path,expected",
    [("/downloads/a/b.mkv", "/shared/input/a/b.mkv"), ("/otra/b.mkv", "/otra/b.mkv")],
)
def test_ruta_de_entrada_para_el_motor(path, expected):
    assert _library().engine_input(path) == expected


@pytest.mark.parametrize(
    "path,expected",
    [
        ("/downloads/a/b.mp4", "/shared/outputs/a/b.mp4"),
        ("/media/movies/western/b.mp4", "/shared/outputs/b.mp4"),
        ("/otra/b.mp4", "/otra/b.mp4"),
    ],
)
def test_ruta_de_salida_para_el_motor(path, expected):
    assert _library().engine_output(path) == expected


def test_move_to_final_no_toca_un_destino_que_ya_existe(tmp_path: Path):
    """A-09: la codificación nueva y el archivo de la biblioteca se conservan."""
    shared_dir = tmp_path / "shared"
    shared_dir.mkdir()
    staged = shared_dir / "peli.mp4"
    staged.write_bytes(b"nuevo")
    final_path = tmp_path / "movies" / "peli.mp4"
    final_path.parent.mkdir()
    final_path.write_bytes(b"biblioteca")

    assert _library(shared_dir).publish(str(final_path)) is False
    assert final_path.read_bytes() == b"biblioteca"
    assert staged.read_bytes() == b"nuevo"
