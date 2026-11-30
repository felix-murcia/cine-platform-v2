"""Reglas de idioma de los títulos de torrent (replican las del legacy)."""

import re


def _any_of(*patterns: str) -> re.Pattern[str]:
    return re.compile("|".join(patterns), re.IGNORECASE)


_SPAIN = _any_of(
    r"\[esp\]",
    r"\b(español|spanish|castellano|spain|es-es)\b",
    r"\bdoblado al español\b",
)
# La variante latina excluye aunque el título también diga «Spanish».
_LATIN = _any_of(
    r"\b(latin[oa]?|latam|es-(la|mx|ar|co|cl|ve)|mexican[oa]?|méxico|mexico)\b",
    r"(spanish|español|audio|castellano|doblaje)\s+latin",
    r"latin\s+spanish",
)


def is_spain_spanish(title: str) -> bool:
    return bool(_SPAIN.search(title)) and not _LATIN.search(title)
