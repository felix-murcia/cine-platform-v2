"""Traduce un título de IMDb GraphQL a las claves de formato OMDB."""

_MONTH_NAMES = (
    "",
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
_NA = "N/A"


def to_omdb_format(raw: dict, imdb_id: str) -> dict:
    rating = _section(raw, "ratingsSummary").get("aggregateRating")
    votes = _section(raw, "ratingsSummary").get("voteCount")
    metascore = (_section(raw, "metacritic").get("metascore") or {}).get("score")
    series = "Series" in _section(raw, "titleType").get("text", "")
    return {
        "Title": _section(raw, "titleText").get("text", _NA),
        "Year": _year(raw),
        "Rated": _section(raw, "certificate").get("rating", _NA),
        "Released": _released(raw),
        "Runtime": _runtime(raw),
        "Genre": _joined(raw, "genres", "genres"),
        "Director": _credits(raw, "directors"),
        "Writer": _credits(raw, "writers"),
        "Actors": _credits(raw, "cast"),
        "Plot": (_section(raw, "plot").get("plotText") or {}).get("plainText", _NA),
        "Language": _joined(raw, "spokenLanguages", "spokenLanguages"),
        "Country": _joined(raw, "countriesOfOrigin", "countries"),
        "Awards": _awards(raw),
        "Poster": _poster(raw),
        "Trailer": _section(raw, "trailer").get("embedUrl") or None,
        "Ratings": _ratings(rating, metascore),
        "Metascore": str(metascore) if metascore else _NA,
        "imdbRating": str(rating) if rating else _NA,
        "imdbVotes": str(votes) if votes else _NA,
        "imdbID": imdb_id,
        "Type": "series" if series else "movie",
        "DVD": _NA,
        "BoxOffice": _box_office(raw),
        "Production": _NA,
        "Website": _NA,
        "Response": "True",
    }


def _section(raw: dict, key: str) -> dict:
    return raw.get(key) or {}


def _credits(raw: dict, key: str) -> str:
    names = (
        edge.get("node", {}).get("name", {}).get("nameText", {}).get("text")
        for edge in _section(raw, key).get("edges") or []
    )
    return ", ".join(name for name in names if name) or _NA


def _joined(raw: dict, key: str, nested: str) -> str:
    """La lista llega sola o bajo `nested`; sus elementos, como {"text"} o cadena."""
    items = raw.get(key) or []
    if isinstance(items, dict):
        items = items.get(nested) or []
    values = (
        item.get("text") if isinstance(item, dict) else item
        for item in items
        if isinstance(item, (dict, str))
    )
    return ", ".join(value for value in values if value) or _NA


def _year(raw: dict) -> str:
    release = _section(raw, "releaseYear")
    year = release.get("year")
    if release.get("endYear"):
        return f"{year}–{release['endYear']}"
    return str(year) if year else _NA


def _released(raw: dict) -> str:
    date = _section(raw, "releaseDate")
    year, month, day = date.get("year"), date.get("month"), date.get("day")
    if not (year and month and day):
        return _NA
    month_name = _MONTH_NAMES[month] if 1 <= month <= 12 else str(month)
    return f"{day:02d} {month_name} {year}"


def _runtime(raw: dict) -> str:
    runtime = _section(raw, "runtime")
    displayed = runtime.get("displayableProperty") or {}
    text = displayed.get("value", {}).get("plainText", _NA)
    if text == _NA and runtime.get("seconds"):
        return f"{runtime['seconds'] // 60} min"
    return text


def _ratings(rating, metascore) -> list[dict]:
    ratings = []
    if rating:
        ratings.append({"Source": "Internet Movie Database", "Value": f"{rating}/10"})
    if metascore:
        ratings.append({"Source": "Metacritic", "Value": f"{metascore}/100"})
    return ratings


def _poster(raw: dict) -> str:
    url = _section(raw, "primaryImage").get("url", _NA)
    return url.replace("._V1_.", "._V1_SX500.") if url != _NA else url


def _box_office(raw: dict) -> str:
    amount = (_section(raw, "lifetimeGross").get("total") or {}).get("amount")
    return f"${amount:,.0f}" if amount else _NA


def _awards(raw: dict) -> str:
    summary = _section(raw, "prestigiousAwardSummary")
    counts = (
        ("win", summary.get("wins", 0)),
        ("nomination", summary.get("nominations", 0)),
    )
    parts = [f"{n} {word}{'s' if n != 1 else ''}" for word, n in counts if n]
    return " & ".join(parts) or _NA
