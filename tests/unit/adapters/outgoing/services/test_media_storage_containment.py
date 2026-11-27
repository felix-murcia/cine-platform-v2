"""M-15: las rutas de la base de datos no salen de peliculas ni series."""

import pytest
from src.player.adapters.outgoing.media_storage import FilesystemMediaStorage


@pytest.fixture
def storage(tmp_path):
    for nombre in ("movies", "series", "fuera"):
        (tmp_path / nombre).mkdir()
        (tmp_path / nombre / "v.mp4").write_bytes(b"x")
    return FilesystemMediaStorage(str(tmp_path / "movies"), str(tmp_path / "series"))


@pytest.mark.parametrize(
    "ruta",
    ["{base}/fuera/v.mp4", "movies/../fuera/v.mp4", "../fuera/v.mp4", "series/../fuera/v.mp4"],
)
def test_rechaza_rutas_fuera_de_las_bases(storage, tmp_path, ruta):
    assert storage.resolve(ruta.format(base=tmp_path)) is None


@pytest.mark.parametrize("ruta", ["{base}/movies/v.mp4", "movies/v.mp4", "series/v.mp4", "v.mp4"])
def test_resuelve_rutas_dentro_de_las_bases(storage, tmp_path, ruta):
    assert storage.resolve(ruta.format(base=tmp_path)) is not None
