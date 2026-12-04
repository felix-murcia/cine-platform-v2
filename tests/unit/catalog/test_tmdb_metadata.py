"""ADR-033: TMDB principal, IMDb de reserva y relleno de huecos."""

import asyncio
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from src.catalog.adapters.outgoing.fallback_metadata import FallbackMetadataAdapter
from src.catalog.adapters.outgoing.tmdb_client import TMDBMetadataAdapter
from src.catalog.application.use_cases.complete_metadata import (
    CompleteMetadataUseCase,
)
from src.catalog.domain.models import Movie, Serie
from src.shared.persistence.repository_base import PostgresRepository

MOVIE = {
    "id": 603,
    "imdb_id": "tt0133093",
    "title": "Matrix",
    "release_date": "1999-03-31",
    "overview": "Un hacker.",
    "runtime": 136,
    "vote_average": 8.234,
    "poster_path": "/m.jpg",
    "genres": [{"name": "Acción"}, {"name": "Ciencia ficción"}],
    "production_countries": [{"name": "United States of America"}],
    "spoken_languages": [{"english_name": "English"}],
    "credits": {
        "cast": [{"name": "Keanu Reeves"}],
        "crew": [{"name": "Lana Wachowski", "job": "Director"}],
    },
    "videos": {
        "results": [
            {"site": "YouTube", "type": "Teaser", "key": "t", "iso_639_1": "es"},
            {
                "site": "YouTube",
                "type": "Trailer",
                "key": "en",
                "iso_639_1": "en",
                "official": True,
            },
            {"site": "YouTube", "type": "Trailer", "key": "es", "iso_639_1": "es"},
        ]
    },
}


def _adapter(routes, token="secreto"):
    seen = []

    def handler(request):
        seen.append(request)
        body = routes[request.url.path]
        if isinstance(body, list):
            body = body.pop(0)
        return httpx.Response(200, json=body)

    adapter = TMDBMetadataAdapter(
        token=token,
        api_url="http://tmdb.test/3",
        image_url="http://img.test/w500",
        watch_url="http://video.test/watch?v={key}",
        transport=httpx.MockTransport(handler),
    )
    return adapter, seen


def _fetch(provider, **kwargs):
    return asyncio.run(provider.fetch_metadata(**{"title": "Matrix", **kwargs}))


def test_por_imdb_id_devuelve_el_detalle_con_trailer_en_espanol():
    adapter, seen = _adapter(
        {"/3/find/tt0133093": {"movie_results": [{"id": 603}]}, "/3/movie/603": MOVIE}
    )

    data = _fetch(adapter, imdb_id="tt0133093", media_type="movie")

    assert data["Plot"] == "Un hacker."
    assert data["Director"] == "Lana Wachowski"
    assert data["Actors"] == "Keanu Reeves"
    assert data["Genre"] == "Acción, Ciencia ficción"
    assert (data["Year"], data["Runtime"], data["imdbRating"]) == (
        "1999",
        "136 min",
        "8.2",
    )
    assert data["Poster"] == "http://img.test/w500/m.jpg"
    assert data["imdbID"] == "tt0133093"
    assert data["Trailer"] == "http://video.test/watch?v=es"
    assert all(r.headers["Authorization"] == "Bearer secreto" for r in seen)
    assert all("secreto" not in str(r.url) for r in seen)


def test_por_titulo_elige_el_del_anio_y_pide_la_sinopsis_en_ingles():
    results = [
        {"id": 1, "title": "Matrix", "release_date": "1975-01-01"},
        {"id": 603, "title": "Matrix", "release_date": "1999-03-31"},
    ]
    adapter, _ = _adapter(
        {
            "/3/search/movie": {"results": results},
            "/3/movie/603": [{**MOVIE, "overview": ""}, {"overview": "A hacker."}],
        }
    )

    assert _fetch(adapter, year=1999, media_type="movie")["Plot"] == "A hacker."


def test_serie_con_creador_y_rango_de_anios():
    serie = {
        "id": 7,
        "name": "Dark",
        "first_air_date": "2017-12-01",
        "last_air_date": "2020-06-27",
        "status": "Ended",
        "overview": "x",
        "created_by": [{"name": "Baran bo Odar"}],
        "external_ids": {"imdb_id": "tt5753856"},
    }
    adapter, _ = _adapter(
        {"/3/search/tv": {"results": [{"id": 7, "name": "Dark"}]}, "/3/tv/7": serie}
    )

    data = _fetch(adapter, title="Dark", media_type="serie")

    assert (data["Year"], data["Director"], data["imdbID"], data["Type"]) == (
        "2017–2020",
        "Baran bo Odar",
        "tt5753856",
        "series",
    )


def test_sin_resultados_o_sin_credencial_no_hay_datos():
    adapter, _ = _adapter({"/3/search/movie": {"results": []}})
    assert _fetch(adapter) is None

    sin_token, seen = _adapter({}, token="")
    assert _fetch(sin_token) is None
    assert seen == []


def test_la_reserva_solo_se_usa_si_tmdb_no_responde_con_datos():
    primary, backup = AsyncMock(), AsyncMock()
    backup.fetch_metadata.return_value = {"Title": "imdb"}
    provider = FallbackMetadataAdapter(primary, backup)

    primary.fetch_metadata.return_value = {"Title": "tmdb"}
    assert _fetch(provider) == {"Title": "tmdb"}
    backup.fetch_metadata.assert_not_awaited()

    primary.fetch_metadata.return_value = None
    assert _fetch(provider) == {"Title": "imdb"}
    primary.fetch_metadata.side_effect = httpx.ConnectError("caído")
    assert _fetch(provider) == {"Title": "imdb"}


def test_completar_rellena_huecos_y_trailer_sin_pisar_ni_tocar_el_poster():
    movie = Movie(title="Matrix", plot="Propia", imdb_id="tt0133093")
    movies, series, provider = MagicMock(), MagicMock(), AsyncMock()
    movies.list_all.return_value = [movie]
    series.list_all.return_value = [Serie(name="Dark")]
    provider.fetch_metadata.side_effect = [
        {"Plot": "Otra", "Director": "L", "Poster": "http://x", "Trailer": "http://t"},
        None,
    ]

    result = asyncio.run(
        CompleteMetadataUseCase(movies, series, provider, delay_seconds=0).execute()
    )

    assert (movie.plot, movie.director, movie.trailer_url) == (
        "Propia",
        "L",
        "http://t",
    )
    assert movie.poster is None
    movies.update.assert_called_once_with(movie)
    series.update.assert_not_called()
    assert (result.updated, result.not_found, result.failed) == (1, 1, 0)


def test_completar_en_simulacion_no_escribe_y_un_fallo_no_detiene_el_resto():
    movies, series, provider = MagicMock(), MagicMock(), AsyncMock()
    movies.list_all.return_value = [Movie(title="a"), Movie(title="b")]
    series.list_all.return_value = []
    provider.fetch_metadata.side_effect = [RuntimeError("x"), {"Plot": "p"}]

    result = asyncio.run(
        CompleteMetadataUseCase(movies, series, provider, delay_seconds=0).execute(
            dry_run=True
        )
    )

    movies.update.assert_not_called()
    assert (result.updated, result.failed) == (1, 1)


def _completion(titles, side_effect):
    movies, series, provider = MagicMock(), MagicMock(), AsyncMock()
    movies.list_all.return_value = [Movie(title=t) for t in titles]
    series.list_all.return_value = [Serie(name="s")]
    provider.fetch_metadata.side_effect = side_effect
    use_case = CompleteMetadataUseCase(movies, series, provider, delay_seconds=0)
    return use_case, provider


def test_completar_se_detiene_tras_tres_fallos_seguidos():
    use_case, provider = _completion("abcde", RuntimeError("429"))

    result = asyncio.run(use_case.execute())

    assert provider.fetch_metadata.await_count == 3
    assert (result.failed, result.aborted) == (3, True)


def test_completar_con_limite_no_consulta_mas_titulos():
    use_case, provider = _completion("abcde", [None, None])

    result = asyncio.run(use_case.execute(limit=2))

    assert provider.fetch_metadata.await_count == 2
    assert result.aborted is False


def test_las_listas_caben_en_sus_columnas_sin_partir_nombres():
    largos = [
        {"english_name": f"Language{i}", "name": f"Nombre{i:02d}" * 3}
        for i in range(30)
    ]
    detail = {
        **MOVIE,
        "spoken_languages": largos,
        "genres": largos,
        "production_countries": largos,
        "production_companies": largos,
    }
    adapter, _ = _adapter(
        {"/3/find/tt1": {"movie_results": [{"id": 603}]}, "/3/movie/603": detail}
    )

    data = _fetch(adapter, imdb_id="tt1", media_type="movie")

    limits = {"Language": 50, "Genre": 100, "Country": 100, "Production": 255}
    for key, limit in limits.items():
        assert 0 < len(data[key]) <= limit
    assert data["Language"].split(", ")[-1] == "Language3"


def test_un_guardado_fallido_deshace_la_transaccion():
    session = MagicMock()
    session.commit.side_effect = RuntimeError("valor demasiado largo")

    with pytest.raises(RuntimeError):
        PostgresRepository(session, auto_commit=True)._persist()

    session.rollback.assert_called_once_with()


def _search(results):
    adapter, _ = _adapter(
        {"/3/search/movie": {"results": results}, "/3/movie/603": MOVIE}
    )
    return adapter


def test_con_el_anio_erroneo_se_acepta_un_unico_titulo_exacto():
    adapter = _search([{"id": 603, "title": "Matrix", "release_date": "1999-03-31"}])

    assert _fetch(adapter, year=2003) is not None


def test_con_el_anio_erroneo_no_se_adivina_entre_homonimos_ni_titulos_parecidos():
    homonyms = [{"id": 603, "title": "Matrix"}, {"id": 1, "title": "Matrix"}]

    assert _fetch(_search(homonyms), year=2026) is None
    assert _fetch(_search([{"id": 603, "title": "Matrix 2"}]), year=2026) is None


def test_si_tmdb_no_conoce_el_imdb_id_se_busca_por_titulo():
    adapter, _ = _adapter(
        {
            "/3/find/tt9": {"movie_results": []},
            "/3/search/movie": {"results": [{"id": 603, "title": "Matrix"}]},
            "/3/movie/603": MOVIE,
        }
    )

    assert _fetch(adapter, imdb_id="tt9") is not None


def test_el_titulo_exacto_manda_sobre_el_anio():
    results = [
        {"id": 1, "title": "Matrix 2", "release_date": "2003-01-01"},
        {"id": 603, "title": "Matrix", "release_date": "1999-03-31"},
    ]

    assert _fetch(_search(results), year=2003) is not None


def test_entre_homonimos_decide_el_anio():
    results = [
        {"id": 1, "title": "Matrix", "release_date": "1975-01-01"},
        {"id": 603, "title": "Matrix", "release_date": "1999-03-31"},
    ]

    assert _fetch(_search(results), year=1999) is not None
    assert _fetch(_search(results), year=2026) is None


@pytest.mark.parametrize(("title", "expected"), [("The Matrix", 1999), ("Otra", 2026)])
def test_el_anio_solo_se_corrige_si_el_titulo_es_exacto(title, expected):
    movie = Movie(title=title, year=2026, plot="p", trailer_url="http://t")
    movies, series, provider = MagicMock(), MagicMock(), AsyncMock()
    movies.list_all.return_value = [movie]
    series.list_all.return_value = []
    provider.fetch_metadata.return_value = {
        "Title": "Matrix",
        "OriginalTitle": "The Matrix",
        "Year": "1999",
    }
    use_case = CompleteMetadataUseCase(movies, series, provider, delay_seconds=0)

    asyncio.run(use_case.execute(fix_years=True))

    assert movie.year == expected


def test_un_titulo_exacto_a_mas_de_cinco_anios_no_se_elige():
    results = [{"id": 603, "title": "Matrix", "release_date": "2019-01-01"}]

    assert _fetch(_search(results), year=2012) is None
    assert _fetch(_search(results), year=2014) is not None
