"""Caracterización previa a trocear los scripts largos (hallazgo 75)."""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from scripts import backfill_metadata, download_missing_posters
from src.catalog.domain.models import PosterImage


def _item(imdb_id):
    return MagicMock(imdb_id=imdb_id, plot=None, title="t")


@pytest.mark.parametrize("kind", ["movies", "series"])
@pytest.mark.parametrize("dry_run", [False, True])
def test_cada_desenlace_del_backfill_se_cuenta(kind, dry_run):
    # sin imdb_id, ya completa, error de IMDb, sin datos, sin cambios, con cambios
    items = [_item(None), *(_item(f"tt{n}") for n in range(5))]
    repo = MagicMock()
    repo.list_all.return_value = items
    metadata = MagicMock()
    metadata.fetch_metadata = AsyncMock(side_effect=[OSError("x"), None, {}, {"a": 1}])
    mapper = MagicMock()
    for suffix in ("movie", "serie"):
        getattr(mapper, f"needs_backfill_{suffix}").side_effect = [False] + [True] * 4
        getattr(mapper, f"apply_imdb_{suffix}").side_effect = [False, True]
    sleep = AsyncMock()
    run = getattr(backfill_metadata, f"_backfill_{kind}")

    with (
        patch.object(backfill_metadata, "ImdbMetadataMapper", mapper),
        patch("asyncio.sleep", sleep),
    ):
        counts = asyncio.run(run(repo, metadata, None, dry_run))

    assert counts == (6, 1, 3, 2)
    assert repo.update.call_count == (0 if dry_run else 1)
    # Solo se espera tras una respuesta con datos.
    assert sleep.await_count == 2


@pytest.mark.parametrize("kind", ["movies", "series"])
@pytest.mark.parametrize(("limit", "procesadas"), [(-1, 0), (0, 0), (2, 2)])
def test_el_backfill_respeta_el_limite(kind, limit, procesadas):
    repo = MagicMock()
    repo.list_all.return_value = [_item(None) for _ in range(3)]
    run = getattr(backfill_metadata, f"_backfill_{kind}")

    assert asyncio.run(run(repo, MagicMock(), limit, False)) == (
        procesadas,
        0,
        procesadas,
        0,
    )


@pytest.mark.parametrize(
    ("descarga", "encontrada", "resumen"),
    [
        (OSError("x"), True, (0, 1)),
        (None, True, (0, 1)),
        (b"avif", False, (0, 1)),
        (b"avif", True, (1, 0)),
    ],
)
def test_cada_desenlace_de_la_descarga_se_cuenta(
    caplog, descarga, encontrada, resumen
):
    session = MagicMock()
    session.execute.return_value.fetchall.return_value = [("id", "t", "http://x")]
    repo = MagicMock()
    repo.get_by_id.return_value = MagicMock() if encontrada else None
    poster = MagicMock()
    poster.download_and_convert_to_avif = AsyncMock(side_effect=[descarga])

    with (
        patch.object(download_missing_posters, "new_session", return_value=session),
        patch.object(
            download_missing_posters, "PostgresMovieRepository", return_value=repo
        ),
        patch.object(download_missing_posters, "poster_service", return_value=poster),
        caplog.at_level("INFO", logger="download_missing_posters"),
    ):
        asyncio.run(download_missing_posters.main())

    assert f"Descargados: {resumen[0]}" in caplog.text
    assert f"Fallidos:    {resumen[1]}" in caplog.text


def test_descarga_los_posters_de_series_sin_imagen(caplog):
    sin_imagen = MagicMock(id="s1", has_poster=False, poster="https://e.example/p")
    con_imagen = MagicMock(id="s2", has_poster=True, poster="https://e.example/q")
    repo = MagicMock()
    repo.list_all.return_value = [sin_imagen, con_imagen]
    poster = MagicMock()
    poster.download_and_convert_to_avif = AsyncMock(return_value=b"avif")

    with (
        patch.object(download_missing_posters, "new_session"),
        patch.object(
            download_missing_posters, "PostgresSerieRepository", return_value=repo
        ),
        patch.object(download_missing_posters, "poster_service", return_value=poster),
        caplog.at_level("INFO", logger="download_missing_posters"),
    ):
        asyncio.run(download_missing_posters.main())

    repo.save_poster.assert_called_once_with(
        "s1", PosterImage(b"avif", "image/avif")
    )
    assert "Descargados: 1" in caplog.text
