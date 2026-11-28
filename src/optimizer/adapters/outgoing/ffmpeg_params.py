"""Traducción de un perfil de optimización a argumentos de FFmpeg (NVENC)."""

from src.optimizer.domain.models.optimization_profile import get_profile


def build_encode_params(profile_id: str) -> list[str]:
    p = get_profile(profile_id).parameters
    options = {
        "-c:v": p["codec"],
        "-preset": p["preset"],
        "-cq": p["cq"],
        "-rc": "vbr",
        "-multipass": "fullres",
        "-b:v": p["video_bitrate"],
        "-maxrate": p["maxrate"],
        "-bufsize": p["bufsize"],
        "-rc-lookahead": p["rc_lookahead"],
        "-profile:v": p["h264_profile"],
        "-level": p["level"],
        "-pix_fmt": "yuv420p",
        "-movflags": "+faststart",
        "-avoid_negative_ts": "make_zero",
        "-fflags": "+genpts",
        "-c:a": "aac",
        "-b:a": p["audio_bitrate"],
        "-ac": "2",
        "-ar": "48000",
    }
    if p["resolution"]:
        width, height = p["resolution"].split("x")
        # Reduce hasta caber en el marco: ni amplía ni deforma.
        options["-vf"] = (
            f"scale=w='min({width},iw)':h='min({height},ih)'"
            ":force_original_aspect_ratio=decrease:force_divisible_by=2"
        )
    return [str(item) for pair in options.items() for item in pair]
