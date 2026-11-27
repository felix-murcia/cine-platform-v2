"""Lectura y selección de resultados de la API de sugerencias de IMDb."""

import json
import re

_MOVIE_QIDS = frozenset({"movie", "tvMovie"})
_SERIE_QIDS = frozenset({"tvSeries", "tvMiniSeries", "tvSpecial"})
_ARTICLES = ("the", "a", "an", "el", "la", "los", "las")
_PLAUSIBLE_YEARS = range(1900, 2031)


def parse_suggestions(text: str) -> list[dict]:
    """Lee la respuesta JSON-P, imdb$Titulo({...}).

    Raises:
        json.JSONDecodeError: si la respuesta no contiene JSON válido.
    """
    text = text.strip().removeprefix("imdb$")
    opening, closing = text.find("{"), text.rfind("}")
    if opening >= 0 and closing > opening:
        text = text[opening : closing + 1]
    return json.loads(text).get("d", [])


def best_suggestion(
    results: list[dict], title: str, media_type: str | None, year: int | None
) -> dict | None:
    """Primer título equivalente; si no, el primero del tipo y año pedidos.

    Sin media_type se buscan solo películas y telepelículas.
    """
    qids = _SERIE_QIDS if media_type == "serie" else _MOVIE_QIDS
    candidates = [
        item
        for item in results
        if item.get("qid", "") in qids and _year_matches(item.get("y"), year)
    ]
    exact = (c for c in candidates if _title_matches(c.get("l", ""), title))
    return next(exact, candidates[0] if candidates else None)


def _normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", text.lower())


def _title_matches(candidate: str, searched: str) -> bool:
    first, second = _normalize(candidate), _normalize(searched)
    return first == second or any(
        _without(first, article) == second or _without(second, article) == first
        for article in _ARTICLES
    )


def _without(text: str, article: str) -> str | None:
    return text[len(article) :] if text.startswith(article) else None


def _year_matches(item_year, wanted: int | None) -> bool:
    """Tolerancia de un año; un año imposible en la BD no filtra."""
    if wanted is None or wanted not in _PLAUSIBLE_YEARS:
        return True
    if not item_year:
        return False
    try:
        return abs(int(str(item_year).split("–")[0].strip()) - wanted) <= 1
    except ValueError:
        return False
