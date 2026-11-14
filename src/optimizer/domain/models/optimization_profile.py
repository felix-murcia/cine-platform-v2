"""Perfiles de optimización de video (datos de negocio del dominio)."""
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OptimizationProfile:
    """Perfil de optimización con sus parámetros de codificación."""

    id: str
    name: str
    description: str
    parameters: dict


# Los 5 perfiles del legacy. CRF menor = mayor calidad y mayor archivo.
OPTIMIZATION_PROFILES = (
    OptimizationProfile(
        id="ultra_fast",
        name="Ultra rápido",
        description="Codificación veloz con calidad aceptable, ideal para previsualizaciones.",
        parameters={
            "crf": 28,
            "resolution": "1920x1080",
            "preset": "ultrafast",
            "codec": "libx264",
        },
    ),
    OptimizationProfile(
        id="fast",
        name="Rápido",
        description="Buen equilibrio entre velocidad y tamaño para contenido estándar.",
        parameters={
            "crf": 23,
            "resolution": "1920x1080",
            "preset": "fast",
            "codec": "libx264",
        },
    ),
    OptimizationProfile(
        id="balanced",
        name="Equilibrado",
        description="Perfil predeterminado: calidad visual sólida y tamaño moderado.",
        parameters={
            "crf": 20,
            "resolution": "1920x1080",
            "preset": "medium",
            "codec": "libx264",
        },
    ),
    OptimizationProfile(
        id="high_quality",
        name="Alta calidad",
        description="Calidad elevada para pantallas grandes, archivo más pesado.",
        parameters={
            "crf": 18,
            "resolution": "3840x2160",
            "preset": "slow",
            "codec": "libx264",
        },
    ),
    OptimizationProfile(
        id="master",
        name="Máster",
        description="Calidad máxima sin pérdidas perceptibles, archivo grande.",
        parameters={
            "crf": 16,
            "resolution": "3840x2160",
            "preset": "veryslow",
            "codec": "libx265",
        },
    ),
)


def list_profiles() -> tuple:
    """Devuelve todos los perfiles de optimización disponibles."""
    return OPTIMIZATION_PROFILES
