"""Localización del vídeo de un torrent dentro de las rutas de descarga."""

from types import SimpleNamespace

import pytest

from src.download.adapters.outgoing.transmission_client import (
    TransmissionClientAdapter,
)


@pytest.fixture
def bases(tmp_path):
    first, second = tmp_path / "uno", tmp_path / "dos"
    first.mkdir()
    second.mkdir()
    return first, second


@pytest.fixture
def client(bases, tmp_path, monkeypatch):
    adapter = TransmissionClientAdapter(url="http://transmission")
    paths = (str(tmp_path / "no-existe"), *map(str, bases))
    monkeypatch.setattr(adapter, "SEARCH_PATHS", paths)
    monkeypatch.setattr(
        adapter,
        "get_torrent",
        lambda _id: SimpleNamespace(name="The Matrix (1999)", download_dir="/x"),
    )
    return adapter


def _file(path, size=1):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"x" * size)
    return str(path)


def test_torrent_desconocido(client, monkeypatch):
    monkeypatch.setattr(client, "get_torrent", lambda _id: None)

    assert client.get_torrent_file_path(1) is None


def test_nombre_exacto(client, bases):
    expected = _file(bases[1] / "peli.mkv")

    assert client.get_torrent_file_path(1, "peli.mkv") == expected


def test_nombre_sin_extension(client, bases):
    expected = _file(bases[0] / "peli.mp4")

    assert client.get_torrent_file_path(1, "peli") == expected


def test_el_nombre_exacto_en_otra_base_gana_a_la_extension(client, bases):
    _file(bases[0] / "peli.mkv")
    expected = _file(bases[1] / "peli")

    assert client.get_torrent_file_path(1, "peli") == expected


def test_directorio_coincidente_devuelve_el_video_mayor(client, bases):
    folder = bases[0] / "the.matrix.1999"
    _file(folder / "muestra.mp4", size=1)
    expected = _file(folder / "completa.mkv", size=10)
    _file(folder / "portada.jpg", size=100)

    assert client.get_torrent_file_path(1) == expected


def test_archivo_que_contiene_el_nombre_en_otro_directorio(client, bases):
    expected = _file(bases[0] / "varios" / "x-peli-1080.avi")
    _file(bases[0] / "suelto.txt")

    assert client.get_torrent_file_path(1, "peli") == expected


def test_no_encontrado(client, bases):
    _file(bases[0] / "otra" / "otra.mkv")

    assert client.get_torrent_file_path(1, "peli") is None
