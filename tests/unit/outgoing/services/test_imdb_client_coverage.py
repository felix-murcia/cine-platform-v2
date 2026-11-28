"""Tests de cobertura para IMDBMetadataAdapter (sin backoff, ya cubierto en test_imdb_client.py)."""

from unittest.mock import patch, AsyncMock
import httpx
import pytest

from src.catalog.adapters.outgoing.imdb_client import IMDBMetadataAdapter


def _resp(text="ok", status=200):
    return httpx.Response(status, text=text, request=httpx.Request("GET", "http://x"))


def _json_resp(body, status=200):
    r = httpx.Response(status, request=httpx.Request("POST", "http://x"))
    r._json = body

    def json():
        return r._json

    r.json = json
    return r


def _adapter():
    return IMDBMetadataAdapter()


_JSONP_MATRIX = 'imdb$123({"d":[{"id":"tt1","l":"Matrix","y":"1999","qid":"movie","i":"N/A"}]}'
_JSONP_EMPTY = 'imdb${"d":[]}'
_JSONP_BROKEN = "imdb${nojson"
_JSONP_MIXED = (
    'imdb$123({"d":['
    '{"id":"tt1","l":"Matrix","y":"1999","qid":"movie","i":"N/A"},'
    '{"id":"tt2","l":"Matrix","y":"2021","qid":"tvSeries","i":"N/A"}'
    ']})'
)


def _patch_backoff(adapter, resp):
    return patch.object(adapter, "_fetch_with_backoff", new=AsyncMock(return_value=resp))


@pytest.mark.asyncio
async def test_fetch_metadata_con_imdb_id_llama_fetch_by_imdb_id(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    called = {}

    async def fake_by_imdb_id(imdb_id):
        called["id"] = imdb_id
        return {"Title": "X"}

    async def fake_by_title(title, media_type=None):
        return None

    with patch.object(adapter, "_fetch_by_imdb_id", side_effect=fake_by_imdb_id), patch.object(
        adapter, "_fetch_by_title", side_effect=fake_by_title
    ):
        res = await adapter.fetch_metadata("Cualquier cosa", imdb_id="tt123")
    assert res == {"Title": "X"}
    assert called["id"] == "tt123"


@pytest.mark.asyncio
async def test_fetch_metadata_sin_imdb_id_llama_fetch_by_title(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    called = {}

    async def fake_by_imdb_id(imdb_id):
        return None

    async def fake_by_title(title, media_type=None, year=None):
        called["title"] = title
        called["media_type"] = media_type
        return {"Title": "Y"}

    with patch.object(adapter, "_fetch_by_imdb_id", side_effect=fake_by_imdb_id), patch.object(
        adapter, "_fetch_by_title", side_effect=fake_by_title
    ):
        res = await adapter.fetch_metadata("El Padrino", media_type="movie")
    assert res == {"Title": "Y"}
    assert called["title"] == "El Padrino"
    assert called["media_type"] == "movie"


@pytest.mark.asyncio
async def test_fetch_by_imdb_id_exito(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    body = {"data": {"title": {"titleText": {"text": "Matrix"}}}}
    with _patch_backoff(adapter, _json_resp(body)), patch.object(
        adapter, "_to_omdb_format", return_value={"Title": "Matrix"}
    ) as m:
        res = await adapter._fetch_by_imdb_id("tt1")
    assert res == {"Title": "Matrix"}
    m.assert_called_once()


@pytest.mark.asyncio
async def test_fetch_by_imdb_id_con_errores_graphql_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _json_resp({"errors": []})):
        res = await adapter._fetch_by_imdb_id("tt1")
    assert res is None


@pytest.mark.asyncio
async def test_fetch_by_imdb_id_sin_data_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _json_resp({})):
        res = await adapter._fetch_by_imdb_id("tt1")
    assert res is None


@pytest.mark.asyncio
async def test_fetch_by_imdb_id_sin_title_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _json_resp({"data": {}})):
        res = await adapter._fetch_by_imdb_id("tt1")
    assert res is None


@pytest.mark.asyncio
async def test_fetch_by_title_sin_item_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with patch.object(adapter, "_find_imdb_item", new=AsyncMock(return_value=None)):
        res = await adapter._fetch_by_title("No Existe")
    assert res is None


@pytest.mark.asyncio
async def test_fetch_by_title_item_sin_id_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with patch.object(adapter, "_find_imdb_item", new=AsyncMock(return_value={"l": "X"})):
        res = await adapter._fetch_by_title("X")
    assert res is None


@pytest.mark.asyncio
async def test_fetch_by_title_usa_build_metadata(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with patch.object(
        adapter, "_find_imdb_item", new=AsyncMock(return_value={"id": "tt1", "l": "X"})
    ), patch.object(adapter, "_build_metadata_from_suggestion", return_value={"Title": "X"}) as m:
        res = await adapter._fetch_by_title("X")
    assert res == {"Title": "X"}
    m.assert_called_once()


@pytest.mark.asyncio
async def test_find_imdb_item_jsonp_parsing(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _resp(text=_JSONP_MATRIX)):
        item = await adapter._find_imdb_item("Matrix")
    assert item is not None
    assert item["id"] == "tt1"
    assert item["l"] == "Matrix"


@pytest.mark.asyncio
async def test_find_imdb_item_json_decode_error_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _resp(text=_JSONP_BROKEN)):
        item = await adapter._find_imdb_item("Matrix")
    assert item is None


@pytest.mark.asyncio
async def test_find_imdb_item_sin_resultados_retorna_none(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _resp(text=_JSONP_EMPTY)):
        item = await adapter._find_imdb_item("Matrix")
    assert item is None


@pytest.mark.asyncio
async def test_find_imdb_item_filtra_por_media_type(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    with _patch_backoff(adapter, _resp(text=_JSONP_MIXED)):
        item = await adapter._find_imdb_item("Matrix", media_type="movie")
        assert item["qid"] == "movie"
        item = await adapter._find_imdb_item("Matrix", media_type="serie")
        assert item["qid"] == "tvSeries"


def test_is_available_true():
    assert _adapter().is_available() is True


@pytest.mark.asyncio
async def test_close_llama_aclose():
    adapter = _adapter()
    adapter._client.aclose = AsyncMock()
    await adapter.close()
    adapter._client.aclose.assert_awaited_once()


def test_build_metadata_from_suggestion_pelicula():
    adapter = _adapter()
    item = {"l": "Matrix", "y": "1999", "qid": "movie", "i": "http://poster.jpg"}
    m = IMDBMetadataAdapter._build_metadata_from_suggestion(item, "tt1")
    assert m["Title"] == "Matrix"
    assert m["Year"] == "1999"
    assert m["Poster"] == "http://poster.jpg"
    assert m["imdbID"] == "tt1"
    assert m["Type"] == "movie"


def test_build_metadata_from_suggestion_serie():
    adapter = _adapter()
    item = {"l": "Los Soprano", "y": "1999", "qid": "tvSeries", "i": ["http://p.jpg"]}
    m = IMDBMetadataAdapter._build_metadata_from_suggestion(item, "tt2")
    assert m["Type"] == "series"
    assert m["Poster"] == "http://p.jpg"


def test_build_metadata_from_suggestion_poster_lista_vacia():
    adapter = _adapter()
    item = {"l": "X", "y": "N/A", "qid": "movie", "i": []}
    m = IMDBMetadataAdapter._build_metadata_from_suggestion(item, "tt3")
    assert m["Poster"] == "N/A"
    assert m["Year"] is None


def test_to_omdb_format_basico():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "Matrix"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "primaryImage": {"url": "http://img.jpg"},
        "plot": {"plotText": {"plainText": "Una película"}},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Title"] == "Matrix"
    assert m["Year"] == "1999"
    assert m["Plot"] == "Una película"
    assert m["imdbID"] == "tt1"
    assert m["Type"] == "movie"
    assert m["Poster"] == "http://img.jpg"


def test_to_omdb_format_poster_sx500():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "primaryImage": {"url": "http://img._V1_.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert "._V1_SX500." in m["Poster"]


def test_to_omdb_format_serie():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "Serie"},
        "titleType": {"text": "tvSeries"},
        "releaseYear": {"year": 2020},
        "primaryImage": {"url": "N/A"},
    }
    m = adapter._to_omdb_format(raw, "tt9")
    assert m["Type"] == "series"


@pytest.mark.asyncio
async def test_find_imdb_item_best_match_sin_titulo_exacto(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    text = 'imdb$123({"d":[{"id":"tt2","l":"Otra Película","y":"2021","qid":"movie","i":"N/A"}]}'
    with _patch_backoff(adapter, _resp(text=text)):
        item = await adapter._find_imdb_item("Matrix")
    assert item is not None
    assert item["id"] == "tt2"


@pytest.mark.asyncio
async def test_find_imdb_item_eliminacion_articulo(monkeypatch):
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    text = 'imdb$123({"d":[{"id":"tt1","l":"The Matrix","y":"1999","qid":"movie","i":"N/A"}]}'
    with _patch_backoff(adapter, _resp(text=text)):
        item = await adapter._find_imdb_item("Matrix")
    assert item is not None
    assert item["l"] == "The Matrix"


def test_to_omdb_format_release_date_completo():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "releaseDate": {"year": 1999, "month": 3, "day": 31},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Released"] == "31 Mar 1999"


def test_to_omdb_format_runtime_seconds():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "runtime": {
            "displayableProperty": {"value": {"plainText": "N/A"}},
            "seconds": 7800,
        },
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Runtime"] == "130 min"


def test_to_omdb_format_ratings_y_metascore():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "ratingsSummary": {"aggregateRating": 8.5, "voteCount": 1000},
        "metacritic": {"metascore": {"score": 72}},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["imdbRating"] == "8.5"
    assert m["imdbVotes"] == "1000"
    assert m["Metascore"] == "72"
    assert len(m["Ratings"]) == 2


def test_to_omdb_format_awards():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "prestigiousAwardSummary": {"wins": 2, "nominations": 5},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert "2 wins" in m["Awards"]
    assert "5 nominations" in m["Awards"]


def test_to_omdb_format_total_seasons():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "tvSeries"},
        "releaseYear": {"year": 2020},
        "episodes": {"seasons": [{}, {}, {}]},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Type"] == "series"


def test_to_omdb_format_no_ofrece_trailer():
    """IMDb no lo devuelve (hallazgo 44)."""
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "trailer": {"embedUrl": "http://youtube.com/trailer"},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert "Trailer" not in m


def test_to_omdb_format_box_office():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "lifetimeGross": {"total": {"amount": 1234567}},
        "primaryImage": {"url": "http://img.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["BoxOffice"] == "$1,234,567"


def test_to_omdb_format_poster_na():
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "primaryImage": {},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Poster"] == "N/A"


@pytest.mark.asyncio
async def test_fetch_with_backoff_request_error_retorna_none(monkeypatch):
    """Cubre la rama except httpx.RequestError (líneas 131-133)."""
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )

    async def fetch_que_falla():
        raise httpx.RequestError("boom", request=httpx.Request("GET", "http://x"))

    with patch.object(adapter, "_client") as mock_client:
        mock_client.post = AsyncMock(side_effect=httpx.RequestError("boom"))
        resp = await adapter._fetch_with_backoff(fetch_que_falla)
    assert resp is None


@pytest.mark.asyncio
async def test_fetch_by_imdb_id_end_to_end(monkeypatch):
    """Cubre _fetch inner y el parse de respuesta GraphQL (145-150, 156-165)."""
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    body = {"data": {"title": {"titleText": {"text": "Matrix"}}}}
    mock_resp = _json_resp(body)
    adapter._client.post = AsyncMock(return_value=mock_resp)

    with patch.object(adapter, "_to_omdb_format", return_value={"Title": "Matrix"}) as m:
        res = await adapter._fetch_by_imdb_id("tt1")
    assert res == {"Title": "Matrix"}
    m.assert_called_once()
    adapter._client.post.assert_called_once()


@pytest.mark.asyncio
async def test_find_imdb_item_articulo_en_buscado(monkeypatch):
    """Cubre la rama s.startswith(article) del _title_matches (línea 271)."""
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    # buscado "the matrix" (s empieza con "the"), candidato "matrix"
    text = 'imdb$123({"d":[{"id":"tt1","l":"matrix","y":"1999","qid":"movie","i":"http://p.jpg"}]}'
    adapter._client.get = AsyncMock(return_value=_resp(text=text))
    item = await adapter._find_imdb_item("the matrix", media_type="movie")
    assert item is not None
    assert item["id"] == "tt1"


@pytest.mark.asyncio
async def test_find_imdb_item_end_to_end_pelicula(monkeypatch):
    """Cubre _find_imdb_item con media_type y _build_metadata_from_suggestion."""
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    text = 'imdb$123({"d":[{"id":"tt1","l":"Matrix","y":"1999","qid":"movie","i":"http://p.jpg"}]}'
    mock_resp = _resp(text=text)
    adapter._client.get = AsyncMock(return_value=mock_resp)

    item = await adapter._find_imdb_item("Matrix", media_type="movie")
    assert item is not None
    assert item["id"] == "tt1"


def test_join_list_con_strings_y_otros():
    """Cubre las ramas isinstance str y continue en _join_list (357-360)."""
    adapter = _adapter()
    raw = {
        "titleText": {"text": "X"},
        "titleType": {"text": "movie"},
        "releaseYear": {"year": 1999},
        "genres": [
            {"text": "Acción"},
            "texto_suelto",
            123,
            {},
        ],
        "primaryImage": {"url": "http://p.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Genre"] == "Acción, texto_suelto"


def test_release_year_con_end_year():
    """Cubre la rama ry.get('endYear') (líneas 371-372)."""
    adapter = _adapter()
    raw = {
        "titleText": {"text": "Serie"},
        "titleType": {"text": "tvSeries"},
        "releaseYear": {"year": 1999, "endYear": 2007},
        "primaryImage": {"url": "http://p.jpg"},
    }
    m = adapter._to_omdb_format(raw, "tt1")
    assert m["Year"] == "1999–2007"


@pytest.mark.asyncio
async def test_fetch_metadata_sin_imdb_id_llama_find_imdb_item(monkeypatch):
    """Cubre el enrutamiento fetch_metadata -> _fetch_by_title -> _find_imdb_item."""
    adapter = _adapter()
    monkeypatch.setattr(
        "src.catalog.adapters.outgoing.imdb_client._BACKOFF_BASE_SECONDS", 0
    )
    adapter._client.get = AsyncMock(
        return_value=_resp(
            text='imdb$123({"d":[{"id":"tt1","l":"Matrix","y":"1999","qid":"movie","i":"http://p.jpg"}]}'
        )
    )
    res = await adapter.fetch_metadata("Matrix", media_type="movie")
    assert res is not None
    assert res["Title"] == "Matrix"
    assert res["imdbID"] == "tt1"

