"""Localiza en disco el vídeo de una descarga a partir de su nombre."""

import logging
import os

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = (".mkv", ".mp4", ".avi", ".mov", ".webm", ".m4v")


def locate_video(
    filename: str, normalized: str, bases: tuple[str, ...], normalize
) -> str | None:
    """Busca por nombre exacto, con extensión y dentro de subdirectorios."""
    return (
        _by_exact_name(filename, bases)
        or _by_added_extension(filename, bases)
        or _in_subdirectories(filename, normalized, bases, normalize)
    )


def _first_file(candidates) -> str | None:
    return next((path for path in candidates if os.path.isfile(path)), None)


def _by_exact_name(filename: str, bases: tuple[str, ...]) -> str | None:
    return _first_file(os.path.join(base, filename) for base in bases)


def _by_added_extension(filename: str, bases: tuple[str, ...]) -> str | None:
    return _first_file(
        os.path.join(base, filename + extension)
        for base in bases
        for extension in VIDEO_EXTENSIONS
        if not filename.lower().endswith(extension)
    )


def _in_subdirectories(
    filename: str, normalized: str, bases: tuple[str, ...], normalize
) -> str | None:
    for base in bases:
        for item in _list(base):
            folder = os.path.join(base, item)
            if not os.path.isdir(folder):
                continue
            videos = [f for f in _list(folder) if _is_video(f)]
            if videos and _same_title(normalized, normalize(item)):
                return os.path.join(folder, _largest(folder, videos))
            for video in videos:
                if filename.lower() in video.lower():
                    return os.path.join(folder, video)
    return None


def _list(path: str) -> list[str]:
    try:
        return os.listdir(path)
    except OSError as exc:
        logger.warning("No se puede listar %s: %s", path, exc)
        return []


def _is_video(name: str) -> bool:
    return name.lower().endswith(VIDEO_EXTENSIONS)


def _same_title(first: str, second: str) -> bool:
    """Uno contiene al otro: «The Matrix (1999)» y «thematrix1999»."""
    return bool(first and second) and (first in second or second in first)


def _largest(folder: str, videos: list[str]) -> str:
    def size(name: str) -> int:
        try:
            return os.path.getsize(os.path.join(folder, name))
        except OSError:
            return 0

    return max(videos, key=size)
