"""C-11: el fallo de un elemento no deshace los ya sincronizados."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.application.services.catalog_file_scanner import CatalogFileScanner

pytestmark = pytest.mark.usefixtures("sesion_admin")

V1 = "src.administration.adapters.incoming.admin"


def _barrido(_self, base, **_):
    return sorted(str(p) for p in Path(base).rglob("*.mkv"))


def test_un_elemento_fallido_no_deshace_los_anteriores(client, tmp_path):
    peliculas = tmp_path / "peliculas"
    series = tmp_path / "series"
    series.mkdir()
    for categoria, nombre in (("a", "Alfa (2001).mkv"), ("b", "Beta (2002).mkv")):
        (peliculas / categoria).mkdir(parents=True)
        (peliculas / categoria / nombre).write_bytes(b"x")

    guardar = PostgresMovieRepository.save

    def guardar_o_fallar(repo, movie):
        if movie.title.startswith("Beta"):
            raise RuntimeError("fallo del elemento")
        return guardar(repo, movie)

    sin_metadatos = AsyncMock(return_value=None)
    with (
        patch("src.shared.config.MOVIES_FOLDER", str(peliculas)),
        patch("src.shared.config.SERIES_FOLDER", str(series)),
        patch(f"src.catalog.adapters.outgoing.imdb_client.IMDBMetadataAdapter.fetch_metadata", sin_metadatos),
        patch("asyncio.sleep", AsyncMock()),
        patch.object(PostgresMovieRepository, "save", guardar_o_fallar),
        # Orden de barrido fijo: el fallo llega después del éxito.
        patch.object(CatalogFileScanner, "find_all_video_files", _barrido),
    ):
        response = client.post("/api/v1/admin/sync")

    assert response.status_code == 201, response.text
    assert response.json()["created"] == 1
    assert len(response.json()["errors"]) == 1
    titulos = [m["title"] for m in client.get("/api/v1/catalog/movies").json()["items"]]
    assert len(titulos) == 1 and titulos[0].startswith("Alfa"), titulos


def test_un_backfill_fallido_no_aborta_la_sincronizacion(client, tmp_path):
    for titulo in ("Alfa", "Beta"):
        alta = client.post(
            "/api/v1/catalog/movies",
            json={"title": titulo, "path": f"/x/{titulo}.mkv", "filename": titulo},
        )
        assert alta.status_code == 201, alta.text

    actualizar = PostgresMovieRepository.update

    def actualizar_o_fallar(repo, movie):
        if movie.title == "Beta":
            raise RuntimeError("fallo del elemento")
        return actualizar(repo, movie)

    metadatos = AsyncMock(return_value={"Plot": "sinopsis"})
    with (
        patch("src.shared.config.MOVIES_FOLDER", str(tmp_path)),
        patch("src.shared.config.SERIES_FOLDER", str(tmp_path)),
        patch(f"src.catalog.adapters.outgoing.imdb_client.IMDBMetadataAdapter.fetch_metadata", metadatos),
        patch("asyncio.sleep", AsyncMock()),
        patch.object(PostgresMovieRepository, "update", actualizar_o_fallar),
    ):
        response = client.post("/api/v1/admin/sync")

    assert response.status_code == 201, response.text
    assert len(response.json()["errors"]) == 1
    items = client.get("/api/v1/catalog/movies").json()["items"]
    fuentes = {
        m["title"]: client.get(f"/api/v1/catalog/movies/{m['id']}").json()[
            "metadata_source"
        ]
        for m in items
    }
    assert fuentes == {"Alfa": "imdb", "Beta": "local"}
