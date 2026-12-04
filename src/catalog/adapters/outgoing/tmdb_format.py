"""Traducción de las respuestas de TMDB al formato del proveedor de metadatos."""

_CAST_LIMIT = 20
_ENDED = {"Ended", "Canceled"}


def _names(items: list[dict], key: str = "name", limit: int = 255) -> str | None:
    """Nombres completos separados por comas, sin superar `limit` caracteres."""
    joined = ""
    for name in (i[key] for i in items if i.get(key)):
        candidate = f"{joined}, {name}" if joined else name
        if len(candidate) > limit:
            break
        joined = candidate
    return joined or None


def trailer_url(videos: list[dict], watch_url: str) -> str | None:
    """Tráiler de YouTube: primero en español y, dentro de él, el oficial."""
    trailers = [
        v for v in videos if v.get("type") == "Trailer" and v.get("site") == "YouTube"
    ]
    if not trailers:
        return None
    best = max(
        trailers,
        key=lambda v: (v.get("iso_639_1") == "es", bool(v.get("official"))),
    )
    return watch_url.format(key=best["key"])


def _years(detail: dict) -> str | None:
    start = (detail.get("release_date") or detail.get("first_air_date") or "")[:4]
    if not start:
        return None
    if detail.get("status") not in _ENDED:
        return start
    end = (detail.get("last_air_date") or "")[:4]
    return f"{start}–{end}" if end else start


def to_metadata(detail: dict, is_serie: bool, image_url: str, watch_url: str) -> dict:
    credits = detail.get("credits") or {}
    directors = (
        detail.get("created_by", [])
        if is_serie
        else [c for c in credits.get("crew", []) if c.get("job") == "Director"]
    )
    rating = detail.get("vote_average")
    runtime = detail.get("runtime")
    poster = detail.get("poster_path")
    external = detail.get("external_ids") or detail
    return {
        "Title": detail.get("name" if is_serie else "title"),
        "OriginalTitle": detail.get("original_name" if is_serie else "original_title"),
        "Year": _years(detail),
        "Rated": None,
        "Released": detail.get("release_date") or detail.get("first_air_date"),
        "Runtime": f"{runtime} min" if runtime else None,
        "Genre": _names(detail.get("genres", []), limit=100),
        "Director": _names(directors),
        "Writer": None,
        "Actors": _names(credits.get("cast", [])[:_CAST_LIMIT]),
        "Plot": detail.get("overview") or None,
        "Language": _names(detail.get("spoken_languages", []), "english_name", 50),
        "Country": _names(detail.get("production_countries", []), limit=100),
        "Awards": None,
        "Poster": f"{image_url}{poster}" if poster else None,
        "imdbRating": f"{rating:.1f}" if rating else None,
        "imdbID": external.get("imdb_id") or None,
        "Type": "series" if is_serie else "movie",
        "BoxOffice": None,
        "Production": _names(detail.get("production_companies", [])),
        "Trailer": trailer_url(
            (detail.get("videos") or {}).get("results", []), watch_url
        ),
    }
