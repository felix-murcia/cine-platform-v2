"""Caracterización previa a trocear las funciones largas (hallazgo 75)."""

import subprocess
from unittest.mock import MagicMock

import pytest

from src.player.adapters.outgoing.subtitles import (
    alass_subtitle_sync_adapter as alass,
)
from src.player.adapters.outgoing.subtitles import ffmpeg_subtitle_extractor as ffmpeg
from src.player.adapters.outgoing.subtitles.opensubtitles_adapter import (
    OpenSubtitlesAdapter,
)

_TIMEOUT = subprocess.TimeoutExpired("cmd", 1)


def _done(returncode=0, stdout="", stderr=""):
    return MagicMock(returncode=returncode, stdout=stdout, stderr=stderr)


def _align(monkeypatch, tmp_path, outcomes):
    commands = []

    def run(cmd, **kwargs):
        commands.append(cmd[0])
        outcome = outcomes[len(commands) - 1]
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    output = tmp_path / "out.srt"
    output.write_text("x")
    monkeypatch.setattr(alass.subprocess, "run", run)
    alass.AlassSubtitleSyncAdapter()._align_with_alass("v", "in", str(output))
    return commands


def test_alass_correcto_no_prueba_el_respaldo(monkeypatch, tmp_path):
    assert _align(monkeypatch, tmp_path, [_done()]) == ["alass-cli"]


@pytest.mark.parametrize("fallo", [_done(1, stderr="mal"), _TIMEOUT])
def test_si_alass_falla_se_usa_ffsubsync(monkeypatch, tmp_path, fallo):
    assert _align(monkeypatch, tmp_path, [fallo, _done()]) == ["alass-cli", "ffs"]


@pytest.mark.parametrize(
    ("fallos", "mensaje"),
    [
        (
            [_done(1, stderr="a"), _done(2, stderr="b")],
            "alass-cli (rc=1): a; ffsubsync (rc=2): b",
        ),
        (
            [FileNotFoundError("a"), FileNotFoundError("b")],
            "alass-cli no disponible o timeout: a; ffsubsync no disponible o timeout: b",
        ),
    ],
)
def test_si_fallan_ambos_el_error_reune_los_motivos(
    monkeypatch, tmp_path, fallos, mensaje
):
    with pytest.raises(RuntimeError) as error:
        _align(monkeypatch, tmp_path, fallos)
    assert str(error.value) == (
        "alass-cli y ffsubsync fallaron al sincronizar subtítulos: " + mensaje
    )


@pytest.mark.parametrize(
    "outcome", [_TIMEOUT, _done(1), _done(0, stdout="no es json")]
)
def test_list_tracks_sin_datos_devuelve_lista_vacia(monkeypatch, outcome):
    def run(cmd, **kwargs):
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome

    monkeypatch.setattr(ffmpeg.subprocess, "run", run)
    assert ffmpeg.FFmpegSubtitleExtractor().list_tracks("v.mkv") == []


@pytest.mark.parametrize(
    ("imdb_id", "file_id", "url", "converted", "found"),
    [
        (None, 1, "u", True, False),
        ("tt1", None, "u", True, False),
        ("tt1", 1, None, True, False),
        ("tt1", 1, "u", False, False),
        ("tt1", 1, "u", True, True),
    ],
)
def test_get_or_extract_en_cada_paso(
    tmp_path, imdb_id, file_id, url, converted, found
):
    adapter = OpenSubtitlesAdapter("key")
    adapter._search_subtitles_by_imdb = MagicMock(return_value=file_id)
    adapter._get_download_url = MagicMock(return_value=url)
    adapter._download_and_convert = MagicMock(return_value=converted)

    path = adapter.get_or_extract("v.mkv", None, str(tmp_path), imdb_id=imdb_id)

    assert (path is not None) is found


def test_get_or_extract_sin_clave_o_con_cache(tmp_path):
    assert OpenSubtitlesAdapter("").get_or_extract("v", None, str(tmp_path)) is None

    adapter = OpenSubtitlesAdapter("key")
    adapter._search_subtitles_by_imdb = MagicMock(return_value=1)
    adapter._get_download_url = MagicMock(return_value="u")
    adapter._download_and_convert = MagicMock(
        side_effect=lambda url, path: bool(open(path, "w").close()) or True
    )
    first = adapter.get_or_extract("v", None, str(tmp_path), imdb_id="tt1")
    assert adapter.get_or_extract("v", None, str(tmp_path)) == first
