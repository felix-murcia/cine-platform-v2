"""Sanitizador de nombres de salida del optimizador de torrents.

Reproduce la convención funcional heredada (`StandardSanitizer`):
`Nombre-De-Pelicula-(YYYY)-optimized.mp4`.

Reglas:
1. Conservar el año entre paréntesis tal cual `(YYYY)`.
2. Eliminar todo lo que esté entre corchetes `[...]`.
3. Eliminar palabras de calidad/idioma (Bluray, 720p, Esp, x264, ...).
4. Eliminar acentos y puntuación.
5. Capitalizar cada palabra y unir con guiones.
6. Añadir el sufijo `-optimized` exactamente una vez y extensión `.mp4`.

El módulo es dominio puro: no depende de frameworks ni de infraestructura.
"""

import os
import re
import unicodedata

_OUTPUT_SUFFIX = "-optimized"
_OUTPUT_EXTENSION = ".mp4"

_YEAR_PATTERN = re.compile(r"\((\d{4})\)")
_BRACKET_PATTERN = re.compile(r"\[[^\]]*\]")
_MULTIPLE_SPACES_PATTERN = re.compile(r"\s+")
_NON_WORD_PATTERN = re.compile(r"[^\w\s-]")
_WORD_SEPARATOR_PATTERN = re.compile(r"[\s-]+")
_MULTIPLE_DASHES_PATTERN = re.compile(r"-+")
_TRAILING_SUFFIX_PATTERN = re.compile(r"[-_ ]?optimized$", flags=re.IGNORECASE)

_QUALITY_WORDS = [
    r"\bBluray\b",
    r"\bHDTV\b",
    r"\bWEB-DL\b",
    r"\bWEBRip\b",
    r"\bDVD\b",
    r"\bHDRip\b",
    r"\bBDRip\b",
    r"\b720p\b",
    r"\b1080p\b",
    r"\b2160p\b",
    r"\b4K\b",
    r"\bUHD\b",
    r"\bEsp\b",
    r"\bIng\b",
    r"\bCastellano\b",
    r"\bVO\b",
    r"\bVOSE\b",
    r"\bSubtitulado\b",
    r"\bx264\b",
    r"\bx265\b",
    r"\bHEVC\b",
    r"\bAVC\b",
    r"\bH\.?264\b",
    r"\bH\.?265\b",
]
_QUALITY_PATTERNS = [
    re.compile(pattern, flags=re.IGNORECASE) for pattern in _QUALITY_WORDS
]


def sanitize_optimized_filename(raw_name: str) -> str:
    """Devuelve el nombre de archivo normalizado para una película optimizada.

    Args:
        raw_name: Nombre editable por el usuario, con o sin extensión y con o
            sin el sufijo `-optimized`.

    Returns:
        Nombre `Titulo-(YYYY)-optimized.mp4`.
    """
    base = os.path.splitext(os.path.basename(raw_name or ""))[0]
    base = _TRAILING_SUFFIX_PATTERN.sub("", base.strip())

    year_match = _YEAR_PATTERN.search(base)
    year = year_match.group(0) if year_match else ""
    if year:
        base = base.replace(year, "")

    base = _BRACKET_PATTERN.sub("", base)

    for pattern in _QUALITY_PATTERNS:
        base = pattern.sub("", base)

    base = _MULTIPLE_SPACES_PATTERN.sub(" ", base)
    base = _NON_WORD_PATTERN.sub("", base)
    base = unicodedata.normalize("NFKD", base).encode("ASCII", "ignore").decode("utf-8")

    words = _WORD_SEPARATOR_PATTERN.split(base.strip())
    title = "-".join(word.capitalize() for word in words if word)

    if year:
        title = f"{title}-{year}" if title else year

    title = _MULTIPLE_DASHES_PATTERN.sub("-", title).strip("-")
    return f"{title}{_OUTPUT_SUFFIX}{_OUTPUT_EXTENSION}"
