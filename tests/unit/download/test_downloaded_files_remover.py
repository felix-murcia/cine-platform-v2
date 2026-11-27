"""Tests del removedor de archivos descargados y sus raíces protegidas."""
from pathlib import Path

from src.optimizer.adapters.outgoing.downloaded_files_remover import (
    DownloadedFilesRemover,
)


def _remover(tmp_path: Path) -> DownloadedFilesRemover:
    return DownloadedFilesRemover(
        download_root=str(tmp_path / "downloads"),
        protected_roots=[str(tmp_path / "library")],
    )


def test_borra_archivo_descargado_bajo_la_raiz(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    complete.mkdir(parents=True)
    movie = complete / "Movie.mkv"
    movie.write_bytes(b"x")

    deleted = _remover(tmp_path).remove(
        str(complete), [{"name": "Movie.mkv", "length": 1}]
    )

    assert deleted == [str(movie.resolve())]
    assert not movie.exists()


def test_poda_los_directorios_vacios_hasta_la_raiz(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    nested = complete / "Movie"
    nested.mkdir(parents=True)
    (nested / "Movie.mkv").write_bytes(b"x")

    _remover(tmp_path).remove(str(complete), [{"name": "Movie/Movie.mkv"}])

    assert complete.exists()
    assert not nested.exists()


def test_no_borra_si_el_download_dir_esta_fuera_de_la_raiz(tmp_path):
    outside = tmp_path / "otro"
    outside.mkdir()
    movie = outside / "Movie.mkv"
    movie.write_bytes(b"x")

    deleted = _remover(tmp_path).remove(
        str(outside), [{"name": "Movie.mkv"}]
    )

    assert deleted == []
    assert movie.exists()


def test_no_borra_rutas_que_escapan_con_punto_punto(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    complete.mkdir(parents=True)
    victim = tmp_path / "victima.mkv"
    victim.write_bytes(b"x")

    deleted = _remover(tmp_path).remove(
        str(complete), [{"name": "../../victima.mkv"}]
    )

    assert deleted == []
    assert victim.exists()


def test_no_borra_a_traves_de_un_symlink_hacia_la_biblioteca(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    complete.mkdir(parents=True)
    library = tmp_path / "library"
    library.mkdir()
    optimized = library / "Movie-optimized.mp4"
    optimized.write_bytes(b"x")
    (complete / "Movie.mkv").symlink_to(optimized)

    deleted = _remover(tmp_path).remove(
        str(complete), [{"name": "Movie.mkv"}]
    )

    assert deleted == []
    assert optimized.exists()


def test_no_borra_una_ruta_absoluta_fuera_de_la_raiz(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    complete.mkdir(parents=True)
    library = tmp_path / "library"
    library.mkdir()
    optimized = library / "Movie-optimized.mp4"
    optimized.write_bytes(b"x")

    deleted = _remover(tmp_path).remove(
        str(complete), [{"name": str(optimized)}]
    )

    assert deleted == []
    assert optimized.exists()


def test_sin_download_dir_no_hace_nada(tmp_path):
    assert _remover(tmp_path).remove("", [{"name": "Movie.mkv"}]) == []


def test_ignora_entradas_de_archivo_invalidas(tmp_path):
    root = tmp_path / "downloads"
    complete = root / "complete"
    complete.mkdir(parents=True)

    assert _remover(tmp_path).remove(str(complete), [{"name": ""}, {}]) == []
