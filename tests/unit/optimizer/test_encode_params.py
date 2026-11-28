"""A-10: cada perfil produce sus propios parámetros NVENC (tabla del legacy)."""

import pytest

from src.optimizer.adapters.outgoing.ffmpeg_params import build_encode_params


def _opciones(profile: str) -> dict:
    params = build_encode_params(profile)
    return dict(zip(params[::2], params[1::2], strict=True))


@pytest.mark.parametrize(
    "perfil, preset, cq, video, audio",
    [
        ("ultra_fast", "p1", "28", "500k", "64k"),
        ("fast", "p3", "25", "1200k", "96k"),
        ("balanced", "p4", "23", "2500k", "128k"),
        ("high_quality", "p6", "21", "4000k", "128k"),
        ("master", "p7", "19", "8000k", "192k"),
    ],
)
def test_parametros_por_perfil(perfil, preset, cq, video, audio):
    opciones = _opciones(perfil)

    assert opciones["-c:v"] == "h264_nvenc"
    assert (opciones["-preset"], opciones["-cq"]) == (preset, cq)
    assert (opciones["-b:v"], opciones["-b:a"]) == (video, audio)


def test_reescala_sin_ampliar_ni_deformar():
    filtro = _opciones("balanced")["-vf"]

    assert "min(1280,iw)" in filtro and "min(720,ih)" in filtro
    assert "force_original_aspect_ratio=decrease" in filtro


def test_master_conserva_la_resolucion_original():
    assert "-vf" not in _opciones("master")


def test_perfil_desconocido_usa_balanced():
    assert build_encode_params("inventado") == build_encode_params("balanced")


def test_usa_el_control_de_tasa_vigente_con_dos_pasadas():
    opciones = _opciones("balanced")

    assert (opciones["-rc"], opciones["-multipass"]) == ("vbr", "fullres")
