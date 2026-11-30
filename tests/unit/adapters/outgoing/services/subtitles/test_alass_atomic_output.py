"""Un fallo a medias no deja un .vtt incompleto que luego se reutilice."""

import subprocess

import pytest

from src.player.adapters.outgoing.subtitles.alass_subtitle_sync_adapter import (
    AlassSubtitleSyncAdapter,
)


def test_no_deja_salida_parcial_si_la_conversion_falla(tmp_path, monkeypatch):
    video, source = tmp_path / "v.mkv", tmp_path / "in.srt"
    video.write_bytes(b"v")
    source.write_text("1\n")
    output = tmp_path / "out.synced.vtt"

    def fake_run(command, **kwargs):
        target = command[-1]
        if command[0] == "ffmpeg":
            with open(target, "w", encoding="utf-8") as f:
                f.write("WEBVTT parcial")
            return subprocess.CompletedProcess(command, 1, b"", b"boom")
        with open(target, "w", encoding="utf-8") as f:
            f.write("1\n")
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", fake_run)

    with pytest.raises(RuntimeError):
        AlassSubtitleSyncAdapter().sync_subtitle(
            str(source), str(output), video_path=str(video)
        )

    assert not output.exists()
