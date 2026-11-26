"""Perfiles de optimización de video (datos de negocio del dominio)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class OptimizationProfile:
    """Perfil de optimización con sus parámetros de codificación."""

    id: str
    name: str
    description: str
    parameters: dict


def _perfil(
    id,
    name,
    description,
    preset,
    cq,
    resolution,
    video_bitrate,
    maxrate,
    bufsize,
    rc_lookahead,
    h264_profile,
    level,
    audio_bitrate,
) -> OptimizationProfile:
    return OptimizationProfile(
        id=id,
        name=name,
        description=description,
        parameters={
            "codec": "h264_nvenc",
            "preset": preset,
            "cq": cq,
            "resolution": resolution,
            "video_bitrate": video_bitrate,
            "maxrate": maxrate,
            "bufsize": bufsize,
            "rc_lookahead": rc_lookahead,
            "h264_profile": h264_profile,
            "level": level,
            "audio_bitrate": audio_bitrate,
        },
    )


DEFAULT_PROFILE_ID = "balanced"

# Tabla de codificación NVENC del legacy. CQ menor = mayor calidad y tamaño.
# resolution None = se conserva la original.
OPTIMIZATION_PROFILES = (
    _perfil(
        "ultra_fast",
        "Ultra rápido",
        "Móvil/3G: 480p (500 kbps).",
        "p1",
        28,
        "854x480",
        "500k",
        "750k",
        "1000k",
        20,
        "baseline",
        "3.0",
        "64k",
    ),
    _perfil(
        "fast",
        "Rápido",
        "4G: 480p (1,2 Mbps).",
        "p3",
        25,
        "854x480",
        "1200k",
        "1500k",
        "2400k",
        20,
        "main",
        "3.1",
        "96k",
    ),
    _perfil(
        "balanced",
        "Equilibrado",
        "Predeterminado. WiFi: 720p (2,5 Mbps).",
        "p4",
        23,
        "1280x720",
        "2500k",
        "3000k",
        "5000k",
        25,
        "high",
        "4.0",
        "128k",
    ),
    _perfil(
        "high_quality",
        "Alta calidad",
        "Fibra: 1080p (4 Mbps).",
        "p6",
        21,
        "1920x1080",
        "4000k",
        "4500k",
        "8000k",
        32,
        "high",
        "4.1",
        "128k",
    ),
    _perfil(
        "master",
        "Máster",
        "Resolución original (8 Mbps).",
        "p7",
        19,
        None,
        "8000k",
        "9000k",
        "16000k",
        32,
        "high",
        "5.0",
        "192k",
    ),
)


def get_profile(profile_id: str) -> OptimizationProfile:
    """Perfil por id; los desconocidos usan el predeterminado."""
    by_id = {profile.id: profile for profile in OPTIMIZATION_PROFILES}
    return by_id.get(profile_id) or by_id[DEFAULT_PROFILE_ID]


def list_profiles() -> tuple:
    """Devuelve todos los perfiles de optimización disponibles."""
    return OPTIMIZATION_PROFILES
