"""Localización del vídeo a optimizar (H-03)."""

from types import SimpleNamespace as NS
from unittest.mock import Mock

import pytest
from src.optimizer.adapters.outgoing.input_files import FilesystemInputFiles
from src.optimizer.application.services.resolve_input_file import ResolveInputFile
from src.optimizer.domain.models import OptimizationJob


def _job(**fields):
    return OptimizationJob(id="j", **fields)


def _torrents(path="/downloads/v.mkv"):
    torrents = Mock()
    torrents.get_torrent.return_value = NS(name="v", download_dir="/d", files=[])
    torrents.get_torrent_file_path.return_value = path
    return torrents


def _files(usable=False, found=None):
    files = Mock()
    files.is_file.return_value = usable
    files.find_by_name.return_value = found
    return files


def test_conserva_una_entrada_valida():
    torrents = _torrents()

    path = ResolveInputFile(_files(usable=True), torrents).execute(
        _job(input_path="/x.mkv", torrent_id="1")
    )

    assert path == "/x.mkv"
    torrents.get_torrent.assert_not_called()


def test_pregunta_a_transmission_si_la_entrada_no_es_un_fichero():
    path = ResolveInputFile(_files(), _torrents()).execute(
        _job(input_path="/downloads/carpeta", torrent_id="7")
    )

    assert path == "/downloads/v.mkv"


@pytest.mark.parametrize(
    "torrent_id,torrents", [(None, _torrents()), ("abc", _torrents()), ("7", None)]
)
def test_busca_por_nombre_sin_torrent_utilizable(torrent_id, torrents):
    files = _files(found="/downloads/n.mkv")

    path = ResolveInputFile(files, torrents).execute(
        _job(torrent_id=torrent_id, filename="n")
    )

    assert path == "/downloads/n.mkv"
    files.find_by_name.assert_called_once_with("n")


def test_sin_resultado():
    torrents = Mock()
    torrents.get_torrent.return_value = None

    assert ResolveInputFile(_files(), torrents).execute(_job(torrent_id="7")) is None


@pytest.mark.parametrize(
    "name,relative",
    [("a.mkv", "a.mkv"), ("b", "b.mp4"), ("peli", "sub/La.Peli.2020.mkv")],
)
def test_busqueda_en_disco(tmp_path, name, relative):
    target = tmp_path / relative
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(b"x")

    files = FilesystemInputFiles(
        [str(tmp_path / "no"), str(tmp_path)], allowed_bases=[str(tmp_path)]
    )

    assert files.find_by_name(name) == str(target)
    assert files.find_by_name("otra") is None
    assert files.is_file(str(tmp_path)) is False


def test_la_carpeta_manda_sobre_la_extension(tmp_path):
    first, second = tmp_path / "1", tmp_path / "2"
    first.mkdir()
    second.mkdir()
    (first / "v.mp4").write_bytes(b"x")
    (second / "v.mkv").write_bytes(b"x")

    files = FilesystemInputFiles(
        [str(first), str(second)], allowed_bases=[str(tmp_path)]
    )

    assert files.find_by_name("v") == str(first / "v.mp4")
