"""Tests del sanitizador de nombres de salida de optimización.

Convención heredada de legacy `StandardSanitizer`:
`Nombre-De-Pelicula-(YYYY)-optimized.mp4`.
"""
import pytest

from src.optimizer.domain.services.optimized_filename_sanitizer import (
    sanitize_optimized_filename,
)


@pytest.mark.parametrize(
    "raw, expected",
    [
        (
            "28 años después El templo de los huesos (2026) [Bluray 720p][Esp].mkv",
            "28-Anos-Despues-El-Templo-De-Los-Huesos-(2026)-optimized.mp4",
        ),
        (
            "Jurassic World El renacer (2025) [Bluray 720p][Esp].mkv",
            "Jurassic-World-El-Renacer-(2025)-optimized.mp4",
        ),
        (
            "The Movie (2024) [4K HDR][Ing].mkv",
            "The-Movie-(2024)-optimized.mp4",
        ),
    ],
)
def test_sanitiza_nombres_con_tags_y_acentos(raw, expected):
    assert sanitize_optimized_filename(raw) == expected


def test_no_duplica_el_sufijo_si_ya_viene_incluido():
    assert (
        sanitize_optimized_filename("Al Este Del Oeste (1984)-optimized")
        == "Al-Este-Del-Oeste-(1984)-optimized.mp4"
    )


def test_no_duplica_el_sufijo_con_extension_y_mayusculas():
    assert (
        sanitize_optimized_filename("The Matrix (1999) [1080p]-OPTIMIZED.mp4")
        == "The-Matrix-(1999)-optimized.mp4"
    )


def test_conserva_el_nombre_si_no_hay_anio():
    assert sanitize_optimized_filename("Pelicula Suelta.mp4") == "Pelicula-Suelta-optimized.mp4"


def test_acepta_nombres_ya_separados_por_guiones():
    assert (
        sanitize_optimized_filename("Al-Este-Del-Oeste-(1984)")
        == "Al-Este-Del-Oeste-(1984)-optimized.mp4"
    )


def test_extension_siempre_es_mp4():
    assert sanitize_optimized_filename("Pelicula (2020).avi") == "Pelicula-(2020)-optimized.mp4"


def test_elimina_caracteres_especiales_y_guiones_duplicados():
    assert (
        sanitize_optimized_filename("Al este del oeste (1984)(Foxyfox1912)")
        == "Al-Este-Del-Oeste-Foxyfox1912-(1984)-optimized.mp4"
    )
